from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.exceptions import (
    AuthorizationError,
    ConfigurationError,
    ConflictError,
    InferenceBackendDisabledError,
    InferenceBackendResponseError,
    InferenceBackendUnavailableError,
    ResourceNotFoundError,
    UnsupportedEvaluationExecutionError,
    ValidationError,
)
from app.services.container import ServiceContainer
from app.services.datasets import DatasetService
from app.services.inference_backends import InferenceBackendRequest
from app.services.projection_builder import EvaluationProjection


class EvaluationService:
    def __init__(self, services: ServiceContainer) -> None:
        self._services = services

    def create_evaluation(
        self,
        *,
        project_id: str,
        created_by: str,
        evaluation_type: str,
        metadata: dict[str, Any] | None = None,
        dataset_id: str | None = None,
        model_id: str | None = None,
        checkpoint_id: str | None = None,
    ) -> EvaluationProjection:
        project = self._require_owned_project(project_id, created_by)
        resolved_model_id, resolved_checkpoint_id = self._validate_target(
            project_id=project.id,
            model_id=model_id,
            checkpoint_id=checkpoint_id,
        )
        resolved_dataset_id = self._validate_dataset(project_id=project.id, dataset_id=dataset_id)

        evaluation = EvaluationProjection(
            id=str(uuid4()),
            project_id=project.id,
            evaluation_type=evaluation_type,
            status="pending",
            created_at=datetime.now(timezone.utc).isoformat(),
            created_by=created_by,
            dataset_id=resolved_dataset_id,
            model_id=resolved_model_id,
            checkpoint_id=resolved_checkpoint_id,
            metadata=metadata or {},
        )
        event = self._services.shrikdb_client.append_event(
            stream_id=f"evaluation-{evaluation.id}",
            event_type="evaluation.created",
            payload=evaluation.model_dump(),
            metadata={"actor_user_id": created_by, "project_id": project.id},
        )
        self._services.projection_builder.apply_event(event)
        return evaluation

    def list_evaluations_for_user(self, *, actor_user_id: str, project_id: str | None = None) -> list[EvaluationProjection]:
        if project_id is not None:
            self._require_owned_project(project_id, actor_user_id)

        evaluations: list[EvaluationProjection] = []
        state = self._services.projection_builder.state
        for evaluation in state.evaluations.values():
            project = state.projects.get(evaluation.project_id)
            if project is None or project.created_by != actor_user_id:
                continue
            if project_id is not None and evaluation.project_id != project_id:
                continue
            evaluations.append(evaluation)
        return sorted(evaluations, key=lambda evaluation: evaluation.created_at)

    def get_evaluation_for_user(self, evaluation_id: str, actor_user_id: str) -> EvaluationProjection:
        evaluation = self._services.projection_builder.state.evaluations.get(evaluation_id)
        if evaluation is None:
            raise ResourceNotFoundError("Evaluation not found.")
        self._require_owned_project(evaluation.project_id, actor_user_id)
        return evaluation

    async def start_evaluation(self, *, evaluation_id: str, actor_user_id: str) -> EvaluationProjection:
        evaluation = self.get_evaluation_for_user(evaluation_id, actor_user_id)
        if evaluation.status != "pending":
            raise ConflictError("Only pending evaluations can be started.")
        if self._services.settings.evaluation_backend == "disabled":
            error_message = (
                "Evaluation execution backend is disabled. Configure a real evaluation backend to run evaluations."
            )
            self._append_failed_event(
                evaluation=evaluation,
                actor_user_id=actor_user_id,
                error_message=error_message,
            )
            raise UnsupportedEvaluationExecutionError(error_message)
        if self._services.settings.evaluation_backend == "local":
            return await self._run_local_evaluation(evaluation=evaluation, actor_user_id=actor_user_id)
        raise UnsupportedEvaluationExecutionError("Unsupported evaluation backend configuration.")

    def _require_owned_project(self, project_id: str, actor_user_id: str):
        project = self._services.projection_builder.state.projects.get(project_id)
        if project is None:
            raise ResourceNotFoundError("Project not found.")
        if project.created_by != actor_user_id:
            raise AuthorizationError("You do not have access to this project.")
        return project

    def _validate_dataset(self, *, project_id: str, dataset_id: str | None) -> str | None:
        if dataset_id is None:
            return None
        dataset = self._services.projection_builder.state.datasets.get(dataset_id)
        if dataset is None:
            raise ResourceNotFoundError("Dataset not found.")
        if dataset.project_id != project_id:
            raise ValidationError("Dataset does not belong to the provided project.")
        return dataset.id

    def _validate_target(
        self,
        *,
        project_id: str,
        model_id: str | None,
        checkpoint_id: str | None,
    ) -> tuple[str | None, str | None]:
        if bool(model_id) == bool(checkpoint_id):
            raise ValidationError("Exactly one of model_id or checkpoint_id must be provided.")

        if checkpoint_id is not None:
            checkpoint = self._services.projection_builder.state.checkpoints.get(checkpoint_id)
            if checkpoint is None:
                raise ResourceNotFoundError("Checkpoint not found.")
            if checkpoint.project_id != project_id:
                raise ValidationError("Checkpoint does not belong to the provided project.")
            return None, checkpoint.id

        if model_id is None:
            raise ValidationError("An evaluation target must be provided.")
        model = self._services.projection_builder.state.models.get(model_id)
        if model is None:
            raise ResourceNotFoundError("Model not found.")
        if model.project_id != project_id:
            raise ValidationError("Model does not belong to the provided project.")
        return model.id, None

    async def _run_local_evaluation(
        self,
        *,
        evaluation: EvaluationProjection,
        actor_user_id: str,
    ) -> EvaluationProjection:
        if evaluation.dataset_id is None:
            raise self._fail_and_return_exception(
                evaluation=evaluation,
                actor_user_id=actor_user_id,
                exc=ValidationError("Local evaluation requires a dataset_id."),
            )

        dataset = self._get_dataset(evaluation.dataset_id, evaluation.project_id)
        start_event = self._services.shrikdb_client.append_event(
            stream_id=f"evaluation-{evaluation.id}",
            event_type="evaluation.started",
            payload={"id": evaluation.id, "started_at": datetime.now(timezone.utc).isoformat()},
            metadata={"actor_user_id": actor_user_id, "project_id": evaluation.project_id},
        )
        self._services.projection_builder.apply_event(start_event)

        attempted_case_count = 0
        completed_case_count = 0
        completed_reference_case_count = 0
        exact_match_count = 0
        total_case_count = 0
        total_reference_case_count = 0

        try:
            cases = self._load_evaluation_cases(dataset)
            total_case_count = len(cases)
            total_reference_case_count = sum(1 for case in cases if case["expected_output"] is not None)
            defaults = self._get_user_inference_defaults(evaluation.created_by)

            for index, case in enumerate(cases):
                attempted_case_count += 1
                result = await self._services.inference_backend.generate(
                    InferenceBackendRequest(
                        prompt=case["prompt"],
                        max_tokens=defaults["max_tokens"],
                        temperature=defaults["temperature"],
                        top_p=defaults["top_p"],
                        metadata={
                            "evaluation_id": evaluation.id,
                            "case_index": index,
                            "evaluation_type": evaluation.evaluation_type,
                        },
                    )
                )
                completed_case_count += 1
                expected_output = case["expected_output"]
                if expected_output is not None:
                    completed_reference_case_count += 1
                    if result.output_text.strip() == expected_output:
                        exact_match_count += 1

            metrics = self._build_metrics(
                total_case_count=total_case_count,
                attempted_case_count=attempted_case_count,
                completed_case_count=completed_case_count,
                total_reference_case_count=total_reference_case_count,
                completed_reference_case_count=completed_reference_case_count,
                exact_match_count=exact_match_count,
            )
            result_summary = self._build_success_summary(
                completed_case_count=completed_case_count,
                completed_reference_case_count=completed_reference_case_count,
                exact_match_count=exact_match_count,
            )

            completed_event = self._services.shrikdb_client.append_event(
                stream_id=f"evaluation-{evaluation.id}",
                event_type="evaluation.completed",
                payload={
                    "id": evaluation.id,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "result_summary": result_summary,
                    "metrics": metrics,
                },
                metadata={"actor_user_id": actor_user_id, "project_id": evaluation.project_id},
            )
            self._services.projection_builder.apply_event(completed_event)
            return self._services.projection_builder.state.evaluations[evaluation.id]
        except (
            ValidationError,
            ResourceNotFoundError,
            ConfigurationError,
            InferenceBackendDisabledError,
            InferenceBackendUnavailableError,
            InferenceBackendResponseError,
        ) as exc:
            metrics = self._build_metrics(
                total_case_count=total_case_count,
                attempted_case_count=attempted_case_count,
                completed_case_count=completed_case_count,
                total_reference_case_count=total_reference_case_count,
                completed_reference_case_count=completed_reference_case_count,
                exact_match_count=exact_match_count,
            )
            result_summary = self._build_failure_summary(
                completed_case_count=completed_case_count,
                total_case_count=total_case_count,
                error_message=str(exc),
            )
            raise self._fail_and_return_exception(
                evaluation=evaluation,
                actor_user_id=actor_user_id,
                exc=exc,
                metrics=metrics,
                result_summary=result_summary,
            )

    def _get_dataset(self, dataset_id: str, project_id: str):
        dataset = self._services.projection_builder.state.datasets.get(dataset_id)
        if dataset is None:
            raise ResourceNotFoundError("Dataset not found.")
        if dataset.project_id != project_id:
            raise ValidationError("Dataset does not belong to the provided project.")
        return dataset

    def _load_evaluation_cases(self, dataset) -> list[dict[str, str | None]]:
        dataset_path = Path(dataset.file_path).resolve()
        if not dataset_path.exists():
            raise ResourceNotFoundError("Dataset file not found on disk.")

        format_name = dataset.format.lower()
        if format_name == "jsonl":
            records: list[dict[str, Any]] = []
            for line_number, raw_line in enumerate(dataset_path.read_text(encoding="utf-8").splitlines(), start=1):
                stripped = raw_line.strip()
                if not stripped:
                    continue
                try:
                    loaded = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    raise ValidationError(f"Evaluation dataset JSONL parsing failed on line {line_number}.") from exc
                records.append(loaded)
        elif format_name == "json":
            try:
                loaded = json.loads(dataset_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise ValidationError("Evaluation dataset JSON parsing failed.") from exc
            if isinstance(loaded, list):
                records = loaded
            elif isinstance(loaded, dict) and isinstance(loaded.get("cases"), list):
                records = loaded["cases"]
            else:
                raise ValidationError("Evaluation JSON dataset must be a list or an object with a 'cases' list.")
        elif format_name == "csv":
            with dataset_path.open("r", encoding="utf-8", newline="") as csv_file:
                records = list(csv.DictReader(csv_file))
        else:
            raise ValidationError("Local evaluation only supports jsonl, json, and csv datasets.")

        cases: list[dict[str, str | None]] = []
        for index, record in enumerate(records, start=1):
            if not isinstance(record, dict):
                raise ValidationError(f"Evaluation dataset record {index} must be an object.")
            prompt_value = record.get("prompt")
            if not isinstance(prompt_value, str) or not prompt_value.strip():
                raise ValidationError(f"Evaluation dataset record {index} must include a non-empty prompt.")
            expected_output = record.get("expected_output")
            if expected_output is not None:
                if not isinstance(expected_output, str):
                    raise ValidationError(
                        f"Evaluation dataset record {index} expected_output must be a string when present."
                    )
                expected_output = expected_output.strip() or None
            cases.append({"prompt": prompt_value.strip(), "expected_output": expected_output})

        if not cases:
            raise ValidationError("Evaluation dataset did not contain any executable cases.")
        return cases

    def _get_user_inference_defaults(self, user_id: str) -> dict[str, float | int]:
        defaults = self._services.projection_builder.state.user_settings.get(user_id)
        if defaults is None:
            return {"max_tokens": 256, "temperature": 0.7, "top_p": 1.0}
        return {
            "max_tokens": defaults.default_inference_max_tokens,
            "temperature": defaults.default_inference_temperature,
            "top_p": defaults.default_inference_top_p,
        }

    def _build_metrics(
        self,
        *,
        total_case_count: int,
        attempted_case_count: int,
        completed_case_count: int,
        total_reference_case_count: int,
        completed_reference_case_count: int,
        exact_match_count: int,
    ) -> dict[str, int | float | None]:
        exact_match_rate = None
        if completed_reference_case_count > 0:
            exact_match_rate = exact_match_count / completed_reference_case_count
        return {
            "total_case_count": total_case_count,
            "attempted_case_count": attempted_case_count,
            "completed_case_count": completed_case_count,
            "total_reference_case_count": total_reference_case_count,
            "completed_reference_case_count": completed_reference_case_count,
            "exact_match_count": exact_match_count,
            "exact_match_rate": exact_match_rate,
        }

    def _build_success_summary(
        self,
        *,
        completed_case_count: int,
        completed_reference_case_count: int,
        exact_match_count: int,
    ) -> str:
        if completed_reference_case_count == 0:
            return f"Executed {completed_case_count} cases with no expected_output references available."
        return (
            f"Executed {completed_case_count} cases with exact match "
            f"{exact_match_count}/{completed_reference_case_count}."
        )

    def _build_failure_summary(
        self,
        *,
        completed_case_count: int,
        total_case_count: int,
        error_message: str,
    ) -> str | None:
        if total_case_count == 0 and completed_case_count == 0:
            return None
        return f"Execution failed after {completed_case_count}/{total_case_count} completed cases: {error_message}"

    def _append_failed_event(
        self,
        *,
        evaluation: EvaluationProjection,
        actor_user_id: str,
        error_message: str,
        metrics: dict[str, Any] | None = None,
        result_summary: str | None = None,
    ) -> None:
        event_payload: dict[str, Any] = {
            "id": evaluation.id,
            "failed_at": datetime.now(timezone.utc).isoformat(),
            "error_message": error_message,
        }
        if metrics is not None:
            event_payload["metrics"] = metrics
        if result_summary is not None:
            event_payload["result_summary"] = result_summary
        event = self._services.shrikdb_client.append_event(
            stream_id=f"evaluation-{evaluation.id}",
            event_type="evaluation.failed",
            payload=event_payload,
            metadata={"actor_user_id": actor_user_id, "project_id": evaluation.project_id},
        )
        self._services.projection_builder.apply_event(event)

    def _fail_and_return_exception(
        self,
        *,
        evaluation: EvaluationProjection,
        actor_user_id: str,
        exc: Exception,
        metrics: dict[str, Any] | None = None,
        result_summary: str | None = None,
    ) -> Exception:
        self._append_failed_event(
            evaluation=evaluation,
            actor_user_id=actor_user_id,
            error_message=str(exc),
            metrics=metrics,
            result_summary=result_summary,
        )
        return exc
