"use client";

import { useState } from "react";

type Step = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;

export default function PipelinePage() {
  const [currentStep, setCurrentStep] = useState<Step>(1);
  const [llmConfig, setLlmConfig] = useState<any>(null);
  const [file, setFile] = useState<File | null>(null);
  const [profile, setProfile] = useState<any>(null);
  const [instructions, setInstructions] = useState("");
  const [understanding, setUnderstanding] = useState<any>(null);
  const [plan, setPlan] = useState<any>(null);
  const [generatedCode, setGeneratedCode] = useState<any>(null);
  const [executionResult, setExecutionResult] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  // Step 1: LLM Selection
  const handleLLMSelection = (provider: string, apiKey?: string) => {
    setLlmConfig({ provider, apiKey });
    setCurrentStep(2);
  };

  // Step 2: File Upload & Profiling
  const handleFileUpload = async () => {
    if (!file) return;
    
    setIsLoading(true);
    setError("");

    try {
      const formData = new FormData();
      formData.append("file", file);

      const endpoint = file.name.endsWith(".csv")
        ? "http://localhost:8000/api/source/upload/csv"
        : "http://localhost:8000/api/source/upload/excel";

      const response = await fetch(endpoint, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (data.success) {
        setProfile(data);
        setCurrentStep(3);
      } else {
        setError("Failed to upload and profile file");
      }
    } catch (err) {
      setError("Failed to connect to backend");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 3: Get Transformation Understanding
  const handleGetUnderstanding = async () => {
    if (!instructions.trim()) {
      setError("Please enter transformation instructions");
      return;
    }

    setIsLoading(true);
    setError("");

    try {
      const response = await fetch("http://localhost:8000/api/llm/understand", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          instructions,
          schema: profile.schema,
          llm_config: llmConfig,
        }),
      });

      const data = await response.json();

      if (data.success) {
        setUnderstanding(data.understanding);
        setCurrentStep(4);
      } else {
        setError(data.error || "Failed to understand instructions");
      }
    } catch (err) {
      setError("Failed to process instructions");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 4: Generate Transformation Plan
  const handleGeneratePlan = async () => {
    setIsLoading(true);
    setError("");

    try {
      const response = await fetch("http://localhost:8000/api/llm/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          understanding,
          schema: profile.schema,
          llm_config: llmConfig,
        }),
      });

      const data = await response.json();

      if (data.success) {
        setPlan(data.plan);
        setCurrentStep(5);
      } else {
        setError(data.error || "Failed to generate plan");
      }
    } catch (err) {
      setError("Failed to generate transformation plan");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 5: Generate & Validate Code
  const handleGenerateCode = async () => {
    setIsLoading(true);
    setError("");

    try {
      const response = await fetch("http://localhost:8000/api/llm/generate-code", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          plan,
          schema: profile.schema,
          llm_config: llmConfig,
          language: "python", // Default to Python/Polars
        }),
      });

      const data = await response.json();

      if (data.success) {
        setGeneratedCode(data);
        setCurrentStep(6);
      } else {
        setError(data.error || "Failed to generate code");
      }
    } catch (err) {
      setError("Failed to generate code");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 6: Review Confidence Score (auto-advance)
  const handleProceedToExecution = () => {
    if (generatedCode.confidence_score.overall < 70) {
      if (!confirm("Confidence score is below 70%. Do you want to proceed anyway?")) {
        return;
      }
    }
    setCurrentStep(7);
  };

  // Step 7: Execute Pipeline
  const handleExecute = async () => {
    setIsLoading(true);
    setError("");

    try {
      const response = await fetch("http://localhost:8000/api/source/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code: generatedCode.code,
          language: generatedCode.language,
          file_path: profile.file_path,
        }),
      });

      const data = await response.json();

      if (data.success) {
        setExecutionResult(data);
        setCurrentStep(8);
      } else {
        setError(data.error || "Execution failed");
      }
    } catch (err) {
      setError("Failed to execute pipeline");
    } finally {
      setIsLoading(false);
    }
  };

  // Step 8: Download Results
  const handleDownload = async (format: string) => {
    try {
      const response = await fetch("http://localhost:8000/api/source/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          execution_id: executionResult.execution_id,
          format,
        }),
      });

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `transformed_data.${format}`;
      a.click();
    } catch (err) {
      setError("Failed to download file");
    }
  };

  const steps = [
    "LLM Selection",
    "Data Upload",
    "Transform Instructions",
    "Review Plan",
    "Code Generation",
    "Confidence Score",
    "Execute",
    "Download",
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800 p-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-gray-900 dark:text-white mb-2">
            AI-Driven ETL Pipeline
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Create data transformations using natural language
          </p>
        </div>

        {/* Step Indicator */}
        <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-6 mb-8">
          <div className="flex items-center justify-between">
            {steps.map((step, idx) => (
              <div key={idx} className="flex items-center">
                <div
                  className={`flex items-center justify-center w-10 h-10 rounded-full font-semibold ${
                    idx + 1 === currentStep
                      ? "bg-blue-600 text-white"
                      : idx + 1 < currentStep
                      ? "bg-green-500 text-white"
                      : "bg-gray-200 dark:bg-gray-700 text-gray-500"
                  }`}
                >
                  {idx + 1 < currentStep ? "✓" : idx + 1}
                </div>
                <span
                  className={`ml-2 text-sm font-medium ${
                    idx + 1 === currentStep
                      ? "text-blue-600 dark:text-blue-400"
                      : idx + 1 < currentStep
                      ? "text-green-600 dark:text-green-400"
                      : "text-gray-500"
                  }`}
                >
                  {step}
                </span>
                {idx < steps.length - 1 && (
                  <div
                    className={`w-12 h-1 mx-4 ${
                      idx + 1 < currentStep ? "bg-green-500" : "bg-gray-200 dark:bg-gray-700"
                    }`}
                  />
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Error Display */}
        {error && (
          <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 mb-6">
            <p className="text-red-600 dark:text-red-400">{error}</p>
          </div>
        )}

        {/* Step Content */}
        <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8">
          {/* Step 1: LLM Selection */}
          {currentStep === 1 && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                Select Your LLM Provider
              </h2>
              <div className="grid grid-cols-3 gap-6">
                <button
                  onClick={() => handleLLMSelection("ollama")}
                  className="p-6 border-2 border-gray-300 dark:border-gray-600 rounded-lg hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-all"
                >
                  <h3 className="text-xl font-semibold mb-2">Ollama</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Local LLM - No API key required
                  </p>
                </button>

                <button
                  onClick={() => {
                    const key = prompt("Enter your OpenAI API key:");
                    if (key) handleLLMSelection("gpt", key);
                  }}
                  className="p-6 border-2 border-gray-300 dark:border-gray-600 rounded-lg hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-all"
                >
                  <h3 className="text-xl font-semibold mb-2">GPT</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    OpenAI - Requires API key
                  </p>
                </button>

                <button
                  onClick={() => {
                    const key = prompt("Enter your Gemini API key:");
                    if (key) handleLLMSelection("gemini", key);
                  }}
                  className="p-6 border-2 border-gray-300 dark:border-gray-600 rounded-lg hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-all"
                >
                  <h3 className="text-xl font-semibold mb-2">Gemini</h3>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    Google - Requires API key
                  </p>
                </button>
              </div>
            </div>
          )}

          {/* Step 2: File Upload */}
          {currentStep === 2 && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                Upload Your Data
              </h2>
              <div className="border-2 border-dashed border-gray-300 dark:border-gray-600 rounded-lg p-12 text-center">
                <input
                  type="file"
                  accept=".csv,.xlsx,.xls"
                  onChange={(e) => e.target.files && setFile(e.target.files[0])}
                  className="hidden"
                  id="file-upload"
                />
                <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center">
                  <svg className="w-16 h-16 text-gray-400 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                  </svg>
                  <span className="text-lg font-medium text-gray-700 dark:text-gray-300">
                    {file ? file.name : "Click to upload CSV or Excel file"}
                  </span>
                </label>
              </div>
              <button
                onClick={handleFileUpload}
                disabled={!file || isLoading}
                className="mt-6 w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                {isLoading ? "Uploading & Profiling..." : "Upload & Profile Data"}
              </button>
            </div>
          )}

          {/* Step 3: Transformation Instructions */}
          {currentStep === 3 && profile && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                Describe Your Transformation
              </h2>
              
              {/* Show Data Profile Summary */}
              <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-4 mb-6">
                <h3 className="font-semibold mb-2">Your Data:</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  {profile.profile.row_count.toLocaleString()} rows × {profile.profile.column_count} columns
                </p>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                  Columns: {profile.schema.columns.map((c: any) => c.name).join(", ")}
                </p>
              </div>

              <textarea
                value={instructions}
                onChange={(e) => setInstructions(e.target.value)}
                placeholder="Example: Remove rows where age is null, filter for customers in USA, and calculate total revenue by category"
                className="w-full h-40 p-4 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-900 text-gray-900 dark:text-white"
              />
              
              <button
                onClick={handleGetUnderstanding}
                disabled={isLoading || !instructions.trim()}
                className="mt-6 w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                {isLoading ? "Processing..." : "Continue"}
              </button>
            </div>
          )}

          {/* Step 4: Review Plan */}
          {currentStep === 4 && understanding && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                AI Understanding
              </h2>
              
              <div className="bg-blue-50 dark:bg-blue-900/20 rounded-lg p-6 mb-6">
                <h3 className="font-semibold mb-3">What I understood:</h3>
                <p className="text-gray-700 dark:text-gray-300">{understanding.summary}</p>
                
                {understanding.operations && understanding.operations.length > 0 && (
                  <div className="mt-4">
                    <h4 className="font-semibold mb-2">Operations:</h4>
                    <ul className="list-disc list-inside space-y-1">
                      {understanding.operations.map((op: string, idx: number) => (
                        <li key={idx} className="text-gray-700 dark:text-gray-300">{op}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>

              <div className="flex gap-4">
                <button
                  onClick={() => setCurrentStep(3)}
                  className="flex-1 bg-gray-600 hover:bg-gray-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
                >
                  Modify Instructions
                </button>
                <button
                  onClick={handleGeneratePlan}
                  disabled={isLoading}
                  className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
                >
                  {isLoading ? "Generating Plan..." : "Generate Transformation Plan"}
                </button>
              </div>
            </div>
          )}

          {/* Step 5: Code Generation */}
          {currentStep === 5 && plan && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                Transformation Plan
              </h2>
              
              <div className="space-y-4 mb-6">
                {plan.operations && plan.operations.map((op: any, idx: number) => (
                  <div
                    key={idx}
                    className={`p-4 rounded-lg ${
                      op.is_destructive
                        ? "bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-300"
                        : "bg-gray-50 dark:bg-gray-700"
                    }`}
                  >
                    <div className="flex items-start">
                      <span className="font-semibold mr-2">{idx + 1}.</span>
                      <div className="flex-1">
                        <p className="font-medium">{op.type}</p>
                        <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{op.description}</p>
                        {op.is_destructive && (
                          <p className="text-sm text-yellow-700 dark:text-yellow-400 mt-2">
                            ⚠️ This operation may result in data loss
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="bg-gray-50 dark:bg-gray-700 rounded-lg p-4 mb-6">
                <h3 className="font-semibold mb-2">Expected Changes:</h3>
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  Estimated row change: {plan.estimated_row_change > 0 ? "+" : ""}{plan.estimated_row_change}
                </p>
                {plan.dropped_columns && plan.dropped_columns.length > 0 && (
                  <p className="text-sm text-red-600 dark:text-red-400 mt-1">
                    Dropped columns: {plan.dropped_columns.join(", ")}
                  </p>
                )}
                {plan.added_columns && plan.added_columns.length > 0 && (
                  <p className="text-sm text-green-600 dark:text-green-400 mt-1">
                    Added columns: {plan.added_columns.join(", ")}
                  </p>
                )}
              </div>

              <button
                onClick={handleGenerateCode}
                disabled={isLoading}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                {isLoading ? "Generating Code..." : "Generate & Validate Code"}
              </button>
            </div>
          )}

          {/* Step 6: Confidence Score */}
          {currentStep === 6 && generatedCode && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                Code Generated & Validated
              </h2>
              
              {/* Confidence Score */}
              <div className="bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 rounded-lg p-6 mb-6">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-xl font-semibold">Confidence Score</h3>
                  <div className="text-4xl font-bold">
                    <span className={generatedCode.confidence_score.overall >= 70 ? "text-green-600" : "text-yellow-600"}>
                      {generatedCode.confidence_score.overall.toFixed(0)}%
                    </span>
                  </div>
                </div>
                
                <div className="grid grid-cols-2 gap-4 mt-4">
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Schema Match</p>
                    <p className="text-lg font-semibold">{generatedCode.confidence_score.schema_match.toFixed(0)}%</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Null Handling</p>
                    <p className="text-lg font-semibold">{generatedCode.confidence_score.null_handling.toFixed(0)}%</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Logic Complete</p>
                    <p className="text-lg font-semibold">{generatedCode.confidence_score.logic_completeness.toFixed(0)}%</p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600 dark:text-gray-400">Execution Safety</p>
                    <p className="text-lg font-semibold">{generatedCode.confidence_score.execution_safety.toFixed(0)}%</p>
                  </div>
                </div>

                <p className="text-sm text-gray-600 dark:text-gray-400 mt-4">
                  {generatedCode.confidence_score.explanation}
                </p>
              </div>

              {/* Generated Code */}
              <div className="mb-6">
                <h3 className="font-semibold mb-2">Generated Code ({generatedCode.language}):</h3>
                <pre className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-x-auto text-sm">
                  {generatedCode.code}
                </pre>
              </div>

              <button
                onClick={handleProceedToExecution}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                Proceed to Execution
              </button>
            </div>
          )}

          {/* Step 7: Execute */}
          {currentStep === 7 && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                Execute Pipeline
              </h2>
              
              <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-300 rounded-lg p-6 mb-6">
                <p className="text-yellow-800 dark:text-yellow-400">
                  ⚠️ This will execute the transformation on your data. Make sure you've reviewed the code and confidence score.
                </p>
              </div>

              <button
                onClick={handleExecute}
                disabled={isLoading}
                className="w-full bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                {isLoading ? "Executing..." : "Execute Transformation"}
              </button>
            </div>
          )}

          {/* Step 8: Download */}
          {currentStep === 8 && executionResult && (
            <div>
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                ✅ Transformation Complete!
              </h2>
              
              <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-6 mb-6">
                <h3 className="font-semibold mb-3">Execution Summary:</h3>
                <p className="text-gray-700 dark:text-gray-300">
                  Rows processed: {executionResult.rows_processed.toLocaleString()}
                </p>
                <p className="text-gray-700 dark:text-gray-300">
                  Execution time: {executionResult.execution_time.toFixed(2)}s
                </p>
              </div>

              <h3 className="font-semibold mb-4">Download Transformed Data:</h3>
              <div className="grid grid-cols-3 gap-4">
                <button
                  onClick={() => handleDownload("csv")}
                  className="p-4 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                >
                  Download CSV
                </button>
                <button
                  onClick={() => handleDownload("excel")}
                  className="p-4 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
                >
                  Download Excel
                </button>
                <button
                  onClick={() => handleDownload("parquet")}
                  className="p-4 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors"
                >
                  Download Parquet
                </button>
              </div>

              <button
                onClick={() => {
                  setCurrentStep(1);
                  setProfile(null);
                  setInstructions("");
                  setUnderstanding(null);
                  setPlan(null);
                  setGeneratedCode(null);
                  setExecutionResult(null);
                }}
                className="mt-6 w-full bg-gray-600 hover:bg-gray-700 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
              >
                Start New Pipeline
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
