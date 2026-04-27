# LokiAI — Full Product Requirements Document (PRD)

## 1. Document purpose

This document defines the full LokiAI vision as a **machine learning and deep learning vibecoding platform**.

It explains:

* what LokiAI is
* what problem it solves
* what the final product aims to become
* what capabilities the platform covers across ML and DL
* what users, teams, and AI agents can build with it
* how the system is structured end to end
* what technical stack and tools power it
* how the AI agentic layer works
* how the runtime, tools, datasets, models, evaluation, deployment, and collaboration systems fit together
* what versions and lanes exist
* what the current state is versus the long-term platform vision

This PRD is written so that a founder, PM, engineer, designer, technical writer, investor, or coding agent can understand the complete product direction without needing missing context.

---

## 2. Product name

**LokiAI**

---

## 3. One-line product summary

**LokiAI is a local-first AI vibecoding platform that turns plain-English ML/DL goals into validated workflows for building, training, fine-tuning, evaluating, packaging, and deploying AI systems.**

---

## 4. Expanded product definition

LokiAI is not just a trainer.
It is not just a chat app.
It is not just a model browser.
It is not just an ML agent.

LokiAI is a full **ML/DL creation platform** that combines:

* a desktop product
* an AI-native project workspace
* an agentic workflow engine
* a model and dataset discovery layer
* a runtime and tools manager
* a local execution orchestrator
* an evaluation and observability layer
* an export and deployment system
* a long-term API/SDK/platform surface

The product should make building AI feel like vibecoding:

* the user states intent in natural language
* the system understands the goal
* the system researches, plans, validates, and configures the workflow
* the user approves or edits the plan
* the workflow runs on the user’s hardware or configured target runtime
* the result is testable, observable, exportable, and deployable

In plain terms:

> **LokiAI is a platform where users build ML/DL products by describing what they want, while the system handles the workflow complexity.**

---

## 5. Product thesis

Modern ML/DL development is broken for most builders.

A user who wants to build a real AI system usually has to manually handle:

* environment setup
* GPU/runtime/toolchain installation
* model discovery
* dataset discovery or formatting
* task selection
* script generation
* hyperparameter selection
* compatibility checks
* experiment tracking
* evaluation
* packaging
* deployment
* debugging failures

This creates several problems:

* the toolchain is fragmented
* setup is slow and error-prone
* model and dataset access is scattered
* users often do not know what is actually supported by their hardware
* there is too much hidden complexity between idea and result
* cloud-first tools force cost, privacy, and infra assumptions that many users do not want

LokiAI exists to solve this.

The platform thesis is:

* users should be able to go from idea to trained system through one coherent workflow
* AI should help research, plan, and automate the work
* the platform should still be honest about hardware, data, runtime, and licensing limits
* local-first execution should be a first-class experience
* the system should support both guided no-code/low-code workflows and developer-grade control

---

## 6. Product vision

The long-term vision is to build a **full ML/DL vibecoding platform** that covers the end-to-end lifecycle of AI creation.

That means LokiAI eventually supports:

* project creation
* natural-language workflow design
* autonomous or semi-autonomous research and planning
* data ingestion and validation
* model discovery and compatibility reasoning
* local and external runtime orchestration
* training from scratch where realistic
* fine-tuning and post-training
* evaluation and comparison
* packaging and deployment
* toolchain/runtime management
* artifact lifecycle management
* repeatable, shareable, remixable workflows
* multi-agent and team workflows later

The final product should feel like a hybrid of:

* a local-first AI builder
* an ML operating system
* an agentic ML copilot
* a workflow IDE for model creation

---

## 7. Core positioning

### 7.1 Correct positioning

LokiAI is:

* a local-first AI vibecoding platform
* an ML/DL workflow builder
* a desktop AI creation system
* a hardware-aware model-building platform
* an AI-native orchestration layer for model workflows
* a runtime and tools abstraction layer for ML work
* a build → validate → run → test → export → deploy product

### 7.2 Incorrect positioning

LokiAI is not:

* just another chatbot wrapper
* just a model marketplace
* just a cloud training dashboard
* just a code generator for ML scripts
* just a hosted notebook alternative
* just a one-click universal trainer for every modality and every machine

---

## 8. Core ambition

The most ambitious version of LokiAI is:

> **a platform that replaces the fragmented stack currently needed to go from plain-English intent to a real ML/DL system.**

This includes not only fine-tuning but the full workflow:

* choosing the right path
* validating feasibility
* setting up prerequisites
* generating and running the workflow
* checking output quality
* exporting or deploying the result

The platform is intended to become something broader than a single product lane.

It should cover the full ML/DL creation surface over time.

---

## 9. Problem statement

Users want to build AI products without needing to manually become experts in the full stack of:

* CUDA
* Python environment management
* vendor runtimes
* model hubs
* data preparation
* training frameworks
* evaluation pipelines
* experiment tracking
* deployment stacks
* inference optimizers

Teams want:

* faster iteration
* lower setup burden
* privacy-aware workflows
* more reproducible outputs
* honest hardware-aware planning
* the ability to go from idea to runnable result in one system

LokiAI solves this by turning model building into a productized workflow.

---

## 10. Target users

### 10.1 Primary users

* indie builders
* startup founders
* ML/DL developers
* AI-native product teams
* technical creators
* Windows users with NVIDIA GPUs
* small teams wanting private/local AI workflows
* developers who want to build ML systems faster without manually assembling the whole stack

### 10.2 Secondary users

* agencies building AI products for clients
* privacy-sensitive teams
* students and researchers
* operators building domain AI systems
* internal teams wanting document AI, speech AI, or retrieval systems

### 10.3 Future users

* teams that want collaboration and shared workspaces
* orgs that want managed deployment targets
* multi-user teams with roles and governance
* agentic ML operations teams

---

## 11. Product principles

### 11.1 Chat-first, but not chat-only

Natural language should be a first-class input, but the platform must also support structured controls and power-user overrides.

### 11.2 Local-first by default

Models, datasets, checkpoints, logs, and outputs remain local unless the user explicitly chooses otherwise.

### 11.3 Honest hardware-aware planning

The system must not pretend unsupported jobs are feasible.

### 11.4 No fake execution

No fake training, no fake checkpoints, no fake evaluations, and no fake deployment status.

### 11.5 Workflow-first product design

The product is about complete workflows, not isolated model screens.

### 11.6 AI-assisted, human-governed

The AI can propose, research, and automate, but critical actions should be reviewable and controllable.

### 11.7 Modular runtime architecture

The base product stays relatively thin while tools, runtimes, and packs are installed or enabled as needed.

### 11.8 Privacy and security must be explicit

What syncs, what stays local, and where secrets live must be understandable.

### 11.9 Developer-grade outputs

The result of the platform must be real artifacts, not just demos.

---

## 12. Full platform scope

LokiAI is intended to cover these major product layers.

### 12.1 Project and workspace layer

* projects
* workspaces
* notes
* prompts
* versions
* asset inventory
* runs and job history
* privacy mode

### 12.2 Agentic planning layer

* plain-English goal interpretation
* task inference
* model recommendation
* dataset recommendation
* workflow generation
* tool suggestion
* compatibility reasoning
* fallback planning
* autonomous research and reference gathering

### 12.3 Runtime and tools layer

* system probing
* runtime pack install
* prerequisite detection
* tool installation
* repair flows
* diagnostics
* cache and disk management
* vendor runtime validation

### 12.4 Data layer

* local upload
* external source connection
* schema validation
* data quality checks
* dataset previews
* dataset transformations
* future data versioning

### 12.5 Model layer

* model discovery
* model selection
* base model compatibility
* model registry
* checkpoints
* adapters
* exports
* future remixing and reuse

### 12.6 Training and execution layer

* local fine-tuning
* local inference testing
* limited from-scratch training where realistic
* job orchestration
* queue/state handling
* run monitoring
* runtime-specific backends

### 12.7 Evaluation layer

* quantitative metrics
* qualitative review
* baseline comparison
* failure analysis
* sample inspection
* benchmark-oriented comparisons later

### 12.8 Deployment and export layer

* export bundles
* local endpoints
* deployable artifacts
* serving-package generation
* future target-specific deployment templates

### 12.9 Platform/API layer

* local APIs
* future external APIs
* future SDK/CLI
* future automation hooks
* future agent-to-platform integrations

---

## 13. ML/DL coverage of the full platform

The long-term platform vision is broader than the first versions.

LokiAI should eventually cover these workflow families.

### 13.1 Generative language systems

* instruction-tuned LLMs
* chat assistants
* summarizers
* style transformers
* domain Q&A systems
* code-specialized generation flows

### 13.2 Classification systems

* text classification
* binary classification
* sentiment classification
* intent routing
* moderation/safety classification
* topic and priority classification

### 13.3 Extraction systems

* NER
* token classification
* structured field extraction
* document information extraction

### 13.4 Retrieval and grounding systems

* embeddings
* semantic search
* rerankers
* RAG pipelines
* grounded assistants

### 13.5 Speech systems

* ASR
* TTS
* speaker recognition
* diarization
* wake-word detection later
* audio language workflows later

### 13.6 Seq2seq and transformation systems

* translation
* structured transformation
* format conversion
* code transformation

### 13.7 Vision and multimodal systems (future full lane)

* image classification
* detection
* segmentation
* VLM workflows
* visual embeddings
* document vision workflows

### 13.8 Other ML lanes for later platform growth

* tabular ML
* anomaly detection
* forecasting
* recommender systems
* graph ML
* RL and post-training research tooling

---

## 14. Versioned scope model

## 14.1 v1

v1 is the focused local-first launch.

Core lanes:

* LLM adaptation
* text classification
* ASR/TTS speech

### v1 buildable outputs

* instruction-tuned LLMs
* chat fine-tuned assistants
* summarization fine-tunes
* LoRA/QLoRA adapters
* text/binary/sentiment/intent classifiers
* ASR models
* TTS models
* optional speaker recognition stretch

## 14.2 v1.5

v1.5 expands the platform to more end-model workflows.

Additional lanes:

* NER
* token classification
* translation
* code-specialized fine-tunes
* embedding models
* reranker models
* RAG workflow builder

## 14.3 Full platform vision

The full LokiAI platform covers all the workflow layers described in this PRD, including broader ML/DL coverage over time.

---

## 15. What users can build on the full platform

Users and teams should be able to build:

* customer support assistants
* private knowledge assistants
* custom chatbots
* internal copilots
* document summarizers
* email reply generators
* writing-style generators
* code assistants
* text classifiers
* fraud/not-fraud models
* moderation models
* spam filters
* sentiment analyzers
* intent routers
* named entity extraction systems
* structured extraction pipelines
* semantic search apps
* RAG assistants
* translation systems
* ASR apps
* TTS voice systems
* speaker identification systems
* later: image and multimodal systems

---

## 16. End-user experience summary

The complete user experience should work like this:

1. Install LokiAI
2. Sign in or create account
3. Choose privacy mode
4. Add planner/provider credentials if needed
5. Run system probe
6. Install missing runtime/tools from the Tools tab
7. Create a project
8. Describe what to build in natural language
9. Upload dataset or connect assets
10. Let AI research and generate the workflow
11. Review plan and system warnings
12. Approve and run
13. Watch logs, metrics, checkpoints, and outputs
14. Test locally
15. Export, package, or deploy the result

That is the core LokiAI user journey.

---

## 17. Long-form user workflow

### Step 1 — Download and install

The user downloads the LokiAI desktop app.

### Step 2 — Authentication

The user signs in or creates an account.

### Step 3 — Privacy mode selection

The user chooses:

* Local-only project
* Synced metadata project
* Synced notes/chat project

### Step 4 — Provider and planner setup

The user configures:

* planner LLM provider key
* optional Hugging Face token
* optional Kaggle credentials
* future optional GitHub or external sources

### Step 5 — Machine and runtime probe

The app checks:

* OS
* GPU model/vendor
* VRAM
* RAM
* disk
* drivers
* installed runtimes
* runtime pack status
* vendor prerequisite status

### Step 6 — Tools / Runtime tab actions

The user installs missing tools, runtime packs, and prerequisites.

### Step 7 — Project creation

The user creates a project.

### Step 8 — Goal definition

The user types a goal such as:

* build a chatbot on my Q&A data
* fine-tune a support classifier from this CSV
* create a summarization model for meeting notes
* build a translation workflow for legal docs
* train an embedding model for semantic retrieval

### Step 9 — Asset selection

The user uploads or selects:

* local datasets
* local models
* external datasets
* external models

### Step 10 — AI planning and research

The AI layer:

* interprets the task
* researches the right approach
* checks docs/reference material where applicable
* selects workflow options
* recommends tools and runtime needs
* constructs a concrete plan

### Step 11 — Validation gate

The system validates:

* model access
* dataset access
* license/access state
* hardware compatibility
* runtime sufficiency
* disk requirements
* likely path quality

### Step 12 — User approval

The user approves, edits, or rejects the plan.

### Step 13 — Execution

The workflow runs locally or against an allowed configured runtime path.

### Step 14 — Observability

The user sees:

* status
* logs
* checkpoints
* metrics
* resource usage
* warnings
* outputs

### Step 15 — Testing

The user tests the result locally.

### Step 16 — Evaluation

The user compares metrics, samples, baselines, and failure patterns.

### Step 17 — Export / package / deploy

The user exports a bundle or deployable artifact.

---

## 18. Core UX surfaces

### 18.1 Home

* recent projects
* machine health
* runtime health
* quick actions
* suggestions

### 18.2 Projects

* project list
* privacy mode
* project state
* active runs
* recent artifacts

### 18.3 Models

* local models
* downloaded bases
* adapters
* checkpoints
* supported providers
* model compatibility tags

### 18.4 Datasets

* uploads
* validation results
* preview/schema
* source state

### 18.5 Workflows

* pipeline stages
* run history
* workflow state
* approvals
* execution records

### 18.6 Deployments

* local endpoints
* published exports
* packaged serving targets
* artifact status

### 18.7 Tools / Runtime

* runtime packs
* CUDA checks
* driver checks
* vendor prerequisite installs
* environment repair
* diagnostics
* disk/cache cleanup

### 18.8 Chat Workspace

* project AI chat
* plan builder
* run summary
* approval flow
* logs/evals tabs

### 18.9 Reference and docs surface

* templates
* guides
* supported tasks
* schema references
* troubleshooting help

---

## 19. AI agentic layer

The AI layer is a first-class part of LokiAI.

It should behave like an ML/DL intern, architect, and workflow copilot combined.

### 19.1 Responsibilities

* understand user intent
* infer task type
* recommend models and datasets
* explain tradeoffs
* recommend tools and runtime installs
* do research across supported sources
* convert vague requests into structured workflows
* ask clarifying questions only when necessary
* refuse unsupported or unsafe plans

### 19.2 Agentic loop philosophy

The AI should work through an agentic loop:

* receive user input
* add to context
* plan or respond
* decide whether tools are needed
* route tool calls
* gather results
* update context
* continue until ready for output or approval

### 19.3 Required agentic features

* context management
* long-session compaction
* tool routing
* approval-required actions for destructive or expensive operations
* loop repetition control / doom loop detection
* interruptibility
* logs/events surfaced to UI

### 19.4 Event model

The AI/agent system should emit structured events such as:

* processing
* ready
* assistant_chunk
* assistant_message
* tool_call
* tool_output
* tool_state_change
* approval_required
* turn_complete
* interrupted
* error
* compacted
* shutdown

### 19.5 Future agent modes

* interactive chat mode
* headless task mode
* auto-approve controlled mode
* future background workflows
* future team agents

---

## 20. Architecture overview

The platform architecture is composed of several major layers.

### 20.1 Desktop shell

* **Tauri**
* Windows-first packaging
* hosts frontend and local backend

### 20.2 Frontend

* **React + TypeScript**
* project/workflow/model/dataset/runtime/deployment interfaces
* professional, dark, high-signal UI

### 20.3 Local backend / control plane

* **FastAPI**
* local orchestration layer
* job state
* validation
* runtime pack management
* model registry
* dataset state
* evaluation management
* export generation

### 20.4 Cloud metadata layer

* **ShrikDB**
* accounts
* project shells
* workflow state
* sync metadata
* provider connection metadata
* not heavy artifacts by default

### 20.5 Agent engine layer

* session management
* context manager
* tool router
* planner/research loop
* approval gates
* event emission
* future MCP/plugin support

### 20.6 Discovery and provider layer

* Hugging Face
* Kaggle
* future GitHub/docs/research sources
* planner-model providers such as NIM/OpenAI/Claude

### 20.7 Runtime and execution layer

* local runtime packs
* training backends
* inference backends
* execution adapters
* export builders

### 20.8 Packaging and deployment layer

* local endpoint creation
* export bundles
* deployable artifacts
* future target adapters

---

## 21. Full technical stack

## 21.1 Product and platform stack

* Tauri
* React
* TypeScript
* FastAPI
* ShrikDB

## 21.2 Core ML/DL runtime stack

* PyTorch CUDA
* Transformers
* PEFT
* bitsandbytes
* Accelerate
* Datasets
* Evaluate
* MLflow
* Optuna (optional)

## 21.3 NVIDIA and speech stack

* NeMo
* NeMo AutoModel

## 21.4 Data acceleration and preprocessing

* RAPIDS cuDF
* DALI
* optional future broader acceleration libraries

## 21.5 Export / serving stack

* TensorRT-LLM
* Triton Inference Server
* FastAPI-style serving exports

## 21.6 Agentic layer dependencies

The platform should support an agentic execution system with:

* LLM provider abstraction
* tool specs and handlers
* context management
* event streaming
* approval checks
* loop safety controls

---

## 22. Runtime packs and tools strategy

## 22.1 Base installer

The base installer should remain relatively thin.

It includes:

* app shell
* frontend bundle
* local backend
* system probe
* runtime manager
* planner integration
* workflow and orchestration code

## 22.2 Minimal runtime pack

Purpose:

* speech-first workflows
* baseline local runtime

## 22.3 Full runtime pack

Purpose:

* LLM + speech + broader platform workflows

## 22.4 Tools tab philosophy

The Tools tab is critical.

Instead of one giant installer, LokiAI should:

* detect missing dependencies
* show current state
* install allowed open-source components
* hand off vendor tool installs to official flows where appropriate
* validate environment health after install

## 22.5 Tools tab capabilities

* runtime install/upgrade
* CUDA checks
* driver checks
* vendor prerequisite checks
* official-source installer launch
* environment repair
* disk usage
* cache cleanup
* dependency inspection
* future plugin or extension management

---

## 23. Distribution and licensing strategy

The platform manages three classes of things.

### Class A — LokiAI-owned code and app-bundled permissive components

* app shell
* frontend/backend code
* safe bundled libraries

### Class B — vendor runtimes and system prerequisites

Examples:

* GPU drivers
* CUDA toolkit
* cuDNN
* TensorRT
* Visual Studio / MSVC build tools

These should generally be installed through official vendor channels or validated distributable paths.

### Class C — user-licensed assets

Examples:

* model weights
* datasets
* gated assets
* private assets

These must be downloaded or accessed only after license/access validation.

---

## 24. Privacy, storage, and sync model

### 24.1 Local-only artifacts by default

The following should stay local unless explicitly exported or synced:

* models
* weights
* datasets
* checkpoints
* logs with raw outputs
* caches
* local artifacts

### 24.2 Optional synced project text

Depending on privacy mode, the following may remain local or sync:

* chat history
* plans
* notes
* pasted prompts
* code snippets

### 24.3 Synced metadata

Expected metadata sync includes:

* account record
* project shell
* workflow state
* run status
* provider connection metadata
* artifact inventory metadata

### 24.4 Secret handling

Secrets must be stored locally only using secure local storage.
Cloud metadata stores non-secret connection metadata only.

---

## 25. Support matrix policy

### 25.1 Current primary support

* Windows 11 x64

### 25.2 Conditional support

* Windows 10 x64 where validated

### 25.3 Not supported initially

* macOS
* Linux desktop
* Windows on ARM
* AMD GPU for serious training
* Intel GPU for serious training
* CPU-only serious local training

### 25.4 VRAM-aware planning buckets

* under 8 GB: limited jobs only
* 8–11 GB: small LoRA-class jobs and selected speech flows
* 12–15 GB: selected QLoRA and mid-range jobs
* 16+ GB: broader local fine-tune paths

### 25.5 Compatibility enforcement

The platform must use a machine-readable support matrix, not freehand guessing.

The matrix evaluates:

* OS
* GPU vendor/model
* VRAM
* driver state
* runtime pack state
* dependency health
* task family
* model family
* dataset type
* asset access state

---

## 26. Model and dataset access handling

### 26.1 Asset access states

Every candidate asset must be labeled as:

* Public
* Token-required
* Gated
* Private
* Unavailable

### 26.2 Planning rule

The platform can suggest gated or private assets, but cannot mark them executable until access is verified.

### 26.3 Dataset handling requirements

The system must support:

* upload
* local storage
* schema checks
* malformed record detection
* label validation
* low-data warnings
* duplicate warnings
* source state tracking

### 26.4 Future dataset features

* dataset versioning
* transformation pipelines
* dataset recipes/templates
* shared reusable dataset blueprints

---

## 27. Training and execution model

The platform supports both fine-tuning and selected from-scratch training where realistic.

### 27.1 Fine-tuning-first philosophy

The practical default path is:

* select supported base model
* adapt/fine-tune
* evaluate
* export or deploy

### 27.2 From-scratch support philosophy

From-scratch training should exist where it is realistic and useful, especially for smaller and selected workflow families.

It should not be oversold as:

* universal for all models
* always practical on consumer hardware
* available for every modality by default

### 27.3 Execution surfaces

* local jobs
* local inference tests
* controlled training backends
* future external/remote adapters

### 27.4 Job state and observability

All runs should expose:

* status
* logs
* checkpoints
* metrics
* warnings
* errors
* resource usage where available

---

## 28. Evaluation and quality layer

### 28.1 Evaluation philosophy

Training completion is not enough.
The system must help the user know whether the output is useful.

### 28.2 Per-task evaluation

Examples:

* classifiers: accuracy, precision, recall, F1
* seq2seq: task-appropriate text metrics and samples
* LLM adaptation: sample-based review and task-specific checks
* speech: task-appropriate evals where supported
* embeddings/rerankers: retrieval-quality and ranking metrics where supported

### 28.3 Baseline comparison

Where practical, show:

* base model baseline
* trained result
* quality delta

### 28.4 Failure honesty

The platform must clearly warn when:

* output quality is poor
* data is weak
* evaluation is insufficient
* overfitting is likely
* the run did not improve what matters

---

## 29. Export, package, and deployment model

### 29.1 Platform position on deployment

LokiAI is not primarily a managed cloud hosting company.
Its initial deployment role is:

* export
* package
* optimize
* prepare artifacts
* create local endpoints
* support BYOC and future deployment targets

### 29.2 Supported output shapes

* local inference endpoint
* export package
* adapter export
* checkpoint export
* Hugging Face push where supported
* Triton-compatible serving bundle
* TensorRT-LLM optimized artifact
* FastAPI-style serving export

### 29.3 Future deployment direction

* target templates
* partner runtimes
* semi-managed deployment
* org deployment policies
* future hosted options if business allows

---

## 30. API, CLI, and extensibility direction

LokiAI should eventually become more than the desktop UI.

### 30.1 Local API surface

The desktop app should expose a local API/control plane for:

* projects
* datasets
* models
* workflows
* jobs
* evaluations
* exports
* deployments

### 30.2 Future CLI

A future CLI can support:

* headless runs
* scripted workflows
* CI/CD use cases
* agent integration

### 30.3 Future SDK

A future SDK should support:

* programmatic workflow creation
* automation
* platform integrations
* template reuse

### 30.4 Future extension system

Potential future extension mechanisms:

* built-in tools
* external tool specs
* MCP-style tool integrations
* community workflow packs

---

## 31. Documentation strategy

The platform should eventually have a real documentation site with branches such as:

* Getting Started
* Core Concepts
* Build with LokiAI
* Models
* Datasets
* Workflows
* Tools & Runtime
* Training
* Evaluation
* Deployment
* Privacy & Security
* API Reference
* Troubleshooting
* Release Notes

---

## 32. What LokiAI is building in plain English

LokiAI is building:

* a product where people can build ML and DL systems through natural language and guided workflows
* a local-first runtime and toolchain abstraction layer
* an agentic AI assistant that helps plan and execute model-building tasks
* a real platform that handles setup, validation, execution, evaluation, and export
* a path that eventually covers much more of the ML/DL creation lifecycle than current fragmented tools

---

## 33. Current situation

### 33.1 Current product state

The product is in development.
It has not launched yet.

### 33.2 Current backend reality

The active backend already materially supports:

* sign up / sign in
* system probe
* provider credential handling
* runtime-pack management
* project creation
* persisted goal chat
* AI plan generation
* explicit review and confirmation gates
* preflight validation
* persistent asset-source state
* orchestration
* progress/logs/checkpoints/model registration
* local inference
* evaluations
* export/package flows
* dedicated project bootstrap APIs

### 33.3 Current frontend/product state

Frontend direction is strong and key surfaces exist conceptually and visually, but full integration and workflow completeness still need work.

### 33.4 Current repo/product reality

The product has real foundations but is not yet the fully unified, production-complete full platform described in this PRD.

---

## 34. Current gaps versus full platform vision

The full platform vision is larger than current implementation.

Still incomplete or future-facing areas include:

* full repo unification
* fully locked packaging/runtime matrix
* full modality breadth
* fully mature from-scratch workflows across many lanes
* broader vision/VLM support
* broader classical ML coverage
* more advanced external runtime targets
* mature CLI/SDK/extensibility
* broader collaboration features
* later team/multi-user capabilities

---

## 35. Functional requirements

### 35.1 Account and project requirements

* user can sign up/sign in
* user can create projects
* user can choose privacy mode
* project shell persists

### 35.2 Chat and AI planning requirements

* user can define goals in natural language
* AI generates structured workflows
* AI recommends models/datasets/tools
* user can review/edit/approve plans
* approval is required before execution

### 35.3 System and runtime requirements

* system probe detects machine state
* tools/runtime tab shows missing dependencies
* runtime packs can be installed/upgraded
* vendor runtime issues are surfaced clearly

### 35.4 Data and asset requirements

* datasets can be uploaded
* external sources can be connected
* schema and quality validation is supported
* access state is tracked

### 35.5 Training and run requirements

* local execution supported
* runs have persistent status
* checkpoints/logs/metrics available
* failures surfaced clearly

### 35.6 Evaluation requirements

* evaluations run per supported task family
* outputs visible in understandable UX
* baseline comparison shown where practical

### 35.7 Model and artifact requirements

* models/checkpoints/adapters listed
* exportable artifacts supported
* model registry exists

### 35.8 Deployment/export requirements

* local endpoint generation supported
* artifact export supported
* deployable bundle generation supported

---

## 36. Non-functional requirements

### 36.1 Trustworthiness

The platform must not lie about compatibility, access, or execution.

### 36.2 Reliability

Long jobs must maintain understandable state.

### 36.3 Performance

The UI should remain usable during long-running operations.

### 36.4 Privacy

Local-vs-sync behavior must be explicit.

### 36.5 Security

Secrets must remain local.

### 36.6 Explainability

Users should understand why a workflow is blocked, downgraded, or warned.

### 36.7 Extensibility

The architecture should support future tools, workflows, providers, and runtime targets.

---

## 37. Risks

### Product risks

* scope explosion
* overpromising universal ML coverage too early
* weak differentiation if reduced to “AI writes training code”

### Technical risks

* packaging complexity on Windows
* runtime/toolchain mismatch
* GPU compatibility fragmentation
* dependency conflicts
* disk pressure

### UX risks

* users expect magic instead of constrained realism
* confusion about local vs cloud
* misunderstanding of asset access/licensing

### Operational risks

* gated asset failures
* vendor license/distribution complications
* Windows trust/antivirus friction

### Strategic risks

* commoditization of generic agentic coding features
* stronger-funded competitors building ML agents

The mitigation is to focus LokiAI on:

* local-first product UX
* runtime abstraction
* hardware-aware validation
* workflow completeness
* real export/deployment outputs

---

## 38. Success criteria

The platform is successful when a user can:

* install LokiAI
* pass probe and setup
* create a project
* describe a model goal in plain English
* upload/select assets
* receive a realistic validated plan
* run the workflow
* observe real logs/metrics/checkpoints
* evaluate the output
* export or deploy the result

The broader platform vision succeeds when LokiAI becomes a trusted system for real AI creation rather than a demo-only wrapper.

---

## 39. Suggested implementation phases

### Phase 1 — foundation hardening

* unify repo and source of truth
* stabilize backend contracts
* complete frontend/backend integration
* stabilize system probe and runtime management

### Phase 2 — focused v1 completion

* LLM adaptation
* text classification
* ASR/TTS
* eval/export/test completion

### Phase 3 — tools/runtime maturity

* prerequisite detection
* official-source installer flows
* diagnostics and repair
* runtime pack polish

### Phase 4 — v1.5 expansion

* NER/token classification
* translation
* embeddings/rerankers
* RAG workflow builder
* code-specialized fine-tunes

### Phase 5 — platform generalization

* broader model families
* stronger from-scratch support where realistic
* broader agentic research workflows
* API/CLI/SDK surfaces
* extensibility systems

### Phase 6 — broader ML/DL platform growth

* vision/multimodal
* broader ML families
* team features
* deeper deployment targets

---

## 40. Final product summary for AI agents and teams

LokiAI is a local-first ML/DL vibecoding platform.
It helps users and teams go from natural-language intent to validated AI workflows for building, training, fine-tuning, evaluating, packaging, and deploying AI systems.

It combines:

* project/workspace management
* agentic planning and research
* model and dataset discovery
* runtime and tools management
* hardware-aware validation
* local execution orchestration
* evaluation and export/deployment workflows

The platform begins with focused product lanes and grows toward broader ML/DL coverage over time.

---

## 41. Final decision statement

LokiAI should win by being:

* local-first
* workflow-complete
* hardware-aware
* AI-native
* privacy-aware
* technically honest
* useful for real builders

The final product is not just a model trainer.
It is not just an agent.
It is not just a docs-aware coding tool.

It is a full **ML/DL vibecoding platform** for turning intent into real AI systems.
