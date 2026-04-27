from __future__ import annotations

from datetime import datetime, timezone

from app.services.container import ServiceContainer
from app.services.projection_builder import UserSettingsProjection


class SettingsService:
    def __init__(self, services: ServiceContainer) -> None:
        self._services = services

    def get_settings_for_user(self, user_id: str) -> UserSettingsProjection:
        settings = self._services.projection_builder.state.user_settings.get(user_id)
        if settings is not None:
            return settings
        return UserSettingsProjection(user_id=user_id)

    def update_settings_for_user(
        self,
        *,
        user_id: str,
        updates: dict[str, object],
    ) -> UserSettingsProjection:
        current = self.get_settings_for_user(user_id)
        payload = current.model_dump()
        defaults = UserSettingsProjection(user_id=user_id)

        for field_name, value in updates.items():
            if value is None and field_name != "default_evaluation_type":
                payload[field_name] = getattr(defaults, field_name)
                continue
            payload[field_name] = value

        payload["updated_at"] = datetime.now(timezone.utc).isoformat()
        updated_settings = UserSettingsProjection.model_validate(payload)
        event = self._services.shrikdb_client.append_event(
            stream_id=f"settings-{user_id}",
            event_type="settings.updated",
            payload=updated_settings.model_dump(),
            metadata={"actor_user_id": user_id},
        )
        self._services.projection_builder.apply_event(event)
        return updated_settings
