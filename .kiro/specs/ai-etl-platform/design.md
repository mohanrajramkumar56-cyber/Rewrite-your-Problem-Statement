# Design Document

## 1. System Architecture

The platform is designed with a clear separation of concerns between the frontend, backend, AI layer, and data execution layer. This modular architecture allows for independent development, scaling, and maintenance of each component.

```mermaid
graph TD
    A[Frontend: Next.js] -->|HTTP REST API| B(Backend: FastAPI);
    B -->|LLM Agnostic Client| C{AI Layer: Ollama, GPT, Gemini};
    B -->|Code Generation| D[Validation Engine];
    D -->|Validated Code| E{Execution Engines};
    subgraph Execution Engines
        E1[Polars]
        E2[DuckDB]
    end
    C -->|Generated Code| D;
```

### 1.1. Frontend

- **Framework:** Next.js 14+ with App Router
- **Language:** TypeScript
- **Styling:** TailwindCSS with ShadCN UI components
- **Responsibilities:**
    - User authentication and session management.
    - Providing a user-friendly interface for the ETL workflow.
    - Collecting user input (LLM selection, data source, natural language commands).
    - Displaying data profiles, transformation plans, and execution results.
    - Rendering feedback, errors, and confidence scores.

### 1.2. Backend

- **Framework:** FastAPI
- **Language:** Python 3.11+
- **Responsibilities:**
    - Providing a RESTful API for the frontend.
    - Managing the ETL pipeline state.
    - Interfacing with the AI Layer for code generation.
    - Validating the generated code.
    - Executing the ETL code using the appropriate engine.
    - Managing data sources and outputs.
    - Generating documentation.

### 1.3. AI Layer

- **Providers:** Ollama (local), OpenAI GPT, Google Gemini
- **Responsibilities:**
    - Receiving natural language prompts and schema information from the backend.
    - Generating ETL code (Python/Polars, SQL/DuckDB).
    - Providing a fallback mechanism if one provider fails.

### 1.4. Execution Engines

- **Engines:** Polars, DuckDB
- **Responsibilities:**
    - Executing the validated ETL code.
    - Processing data efficiently, with support for streaming large datasets.
    - Providing performance and resource management.

## 2. Frontend Design

The frontend will be a single-page application (SPA) built with Next.js. The UI will guide the user through the ETL process step-by-step.

### 2.1. Pages

- **/ (Landing Page):** LLM selection and project overview.
- **/upload:** Data source selection and upload.
- **/profiling:** Display data profile and schema.
- **/transform:** Natural language input, transformation plan preview.
- **/execute:** Execution progress and results.
- **/docs:** Pipeline documentation.

### 2.2. Components

- **LLMSelector:** Component for choosing and configuring the LLM.
- **DataSourceSelector:** Component for choosing the data source type.
- **FileUploader:** Component for uploading files.
- **DataProfiler:** Component to display the data profile.
- **TransformationInput:** Text area for natural language commands.
- **PlanViewer:** Component to display the transformation plan.
- **ExecutionMonitor:** Component to show real-time execution progress.
- **ResultsViewer:** Component to display the results of the pipeline.

## 3. Backend Design

The backend will be a FastAPI application with a service-oriented architecture.

### 3.1. API Endpoints

- **`POST /api/v1/llm`:** Configure the LLM provider.
- **`POST /api/v1/data_source`:** Create a new data source.
- **`GET /api/v1/data_source/{id}/profile`:** Get the data profile.
- **`POST /api/v1/pipeline`:** Create a new pipeline with natural language.
- **`GET /api/v1/pipeline/{id}/plan`:** Get the transformation plan.
- **`POST /api/v1/pipeline/{id}/execute`:** Execute the pipeline.
- **`GET /api/v1/pipeline/{id}/status`:** Get the execution status.
- **`GET /api/v1/pipeline/{id}/results`:** Get the pipeline results.
- **`GET /api/v1/pipeline/{id}/docs`:** Get the pipeline documentation.

### 3.2. Services

- **`LLMService`:** Manages interaction with the AI Layer.
- **`DataSourceService`:** Handles data source connections and profiling.
- **`PipelineService`:** Orchestrates the ETL pipeline workflow.
- **`ValidationService`:** Validates generated ETL code.
- **`ExecutionService`:** Executes the ETL code.
- **`DocumentationService`:** Generates pipeline documentation.

### 3.3. Models

Pydantic models will be used for data validation and serialization.

- **`LLMProvider`:** Enum for LLM providers.
- **`DataSource`:** Model for data source configuration.
- **`DataProfile`:** Model for the data profile.
- **`Pipeline`:** Model for the ETL pipeline state.
- **`TransformationPlan`:** Model for the transformation plan.
- **`ExecutionStatus`:** Model for the execution status.

## 4. Data Flow

1.  **User Selects LLM:** Frontend sends LLM selection to the backend.
2.  **User Connects Data Source:** Frontend sends data source info to the backend. Backend profiles the data and returns the profile to the frontend.
3.  **User Provides NL Command:** Frontend sends the natural language command and schema to the backend.
4.  **Backend Generates Code:** Backend sends the command and schema to the AI Layer, which returns generated code.
5.  **Backend Validates Code:** The `ValidationService` checks the code for safety and correctness.
6.  **Backend Creates Plan:** Backend generates a transformation plan and sends it to the frontend for approval.
7.  **User Approves Plan:** Frontend sends approval to the backend.
8.  **Backend Executes Pipeline:** The `ExecutionService` runs the code.
9.  **Backend Returns Results:** Backend sends the results and documentation to the frontend.

## 5. Security Design

- **Read-Only Data Access:** All data sources will be accessed in read-only mode.
- **API Key Encryption:** User-provided API keys will be encrypted at rest.
- **Input Sanitization:** All user input will be sanitized to prevent injection attacks.
- **Execution Sandboxing:** The execution of ETL code will be sandboxed to prevent access to the local filesystem or network.
- **Resource Limits:** Execution will have strict limits on memory, CPU, and time.