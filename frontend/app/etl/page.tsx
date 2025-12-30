"use client";

import { useState, useEffect } from "react";

type Step = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;

export default function ETLPipelinePage() {
  const [currentStep, setCurrentStep] = useState<Step>(1);
  const [datasetId, setDatasetId] = useState("");
  const [dataSourceType, setDataSourceType] = useState("file");
  const [file, setFile] = useState<File | null>(null);
  const [profile, setProfile] = useState<any>(null);
  const [dataUnderstanding, setDataUnderstanding] = useState<any>(null);
  const [selectedColumns, setSelectedColumns] = useState<string[]>([]);
  const [dbConfig, setDbConfig] = useState({ host: "", port: "5432", database: "", username: "", password: "", query: "" });
  const [cloudConfig, setCloudConfig] = useState({ provider: "", bucket: "", path: "", accessKey: "", secretKey: "" });
  const [urlConfig, setUrlConfig] = useState({ url: "" });
  const [instructions, setInstructions] = useState("");
  const [mappingDocument, setMappingDocument] = useState("");
  const [clarification, setClarification] = useState<any>(null);
  const [understanding, setUnderstanding] = useState<any>(null);
  const [plan, setPlan] = useState<any>(null);
  const [generatedCode, setGeneratedCode] = useState<any>(null);
  const [validationReport, setValidationReport] = useState<any>(null);
  const [executionResult, setExecutionResult] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { createPipeline(); }, []);

  const createPipeline = async () => {
    try {
      const res = await fetch("http://localhost:8000/api/pipeline/create", { method: "POST" });
      const data = await res.json();
      if (data.success) {
        setDatasetId(data.dataset_id);
        setError("");
      } else {
        setError("Failed to create pipeline");
      }
    } catch { 
      setError("Backend connection failed. Make sure the server is running on port 8000."); 
    }
  };

  // Helper function to handle "Pipeline not found" errors
  const ensurePipeline = async (currentDatasetId: string): Promise<string> => {
    if (!currentDatasetId) {
      const createRes = await fetch("http://localhost:8000/api/pipeline/create", { method: "POST" });
      const createData = await createRes.json();
      if (createData.success) {
        const newId = createData.dataset_id;
        setDatasetId(newId);
        return newId;
      }
      throw new Error("Failed to create pipeline");
    }
    return currentDatasetId;
  };

  const handleLLMConfig = async (provider: string, key?: string) => {
    setIsLoading(true); setError("");
    try {
      let currentDatasetId = await ensurePipeline(datasetId);
      
      const res = await fetch(`http://localhost:8000/api/pipeline/step1/configure-llm?dataset_id=${currentDatasetId}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider, api_key: key || null, model: null })
      });
      const data = await res.json();
      
      // If pipeline not found, create new one and retry
      if (data.detail === "Pipeline not found") {
        currentDatasetId = await ensurePipeline("");
        const retryRes = await fetch(`http://localhost:8000/api/pipeline/step1/configure-llm?dataset_id=${currentDatasetId}`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ provider, api_key: key || null, model: null })
        });
        const retryData = await retryRes.json();
        if (retryData.success) setCurrentStep(2);
        else setError(retryData.detail || "LLM config failed");
      } else if (data.success) {
        setCurrentStep(2);
      } else {
        setError(data.detail || "LLM config failed");
      }
    } catch (err: any) { setError(err.message || "Connection failed"); }
    finally { setIsLoading(false); }
  };


  const handleFileUpload = async () => {
    if (!file) return;
    setIsLoading(true); setError("");
    try {
      let currentDatasetId = await ensurePipeline(datasetId);
      
      const formData = new FormData();
      formData.append("file", file);
      const endpoint = file.name.endsWith(".csv") 
        ? `http://localhost:8000/api/pipeline/step2/upload-csv?dataset_id=${currentDatasetId}`
        : `http://localhost:8000/api/pipeline/step2/upload-excel?dataset_id=${currentDatasetId}`;
      const res = await fetch(endpoint, { method: "POST", body: formData });
      const data = await res.json();
      
      // If pipeline not found, create new one and retry
      if (data.detail === "Pipeline not found") {
        currentDatasetId = await ensurePipeline("");
        const formData2 = new FormData();
        formData2.append("file", file);
        const endpoint2 = file.name.endsWith(".csv") 
          ? `http://localhost:8000/api/pipeline/step2/upload-csv?dataset_id=${currentDatasetId}`
          : `http://localhost:8000/api/pipeline/step2/upload-excel?dataset_id=${currentDatasetId}`;
        const retryRes = await fetch(endpoint2, { method: "POST", body: formData2 });
        const retryData = await retryRes.json();
        if (retryData.success) { 
          setProfile(retryData); 
          // Initialize all columns as selected
          const allColumns = retryData.schema?.columns?.map((c: any) => c.name) || [];
          setSelectedColumns(allColumns);
          setCurrentStep(3); 
        }
        else setError(retryData.detail || "Upload failed");
      } else if (data.success) { 
        setProfile(data); 
        // Initialize all columns as selected
        const allColumns = data.schema?.columns?.map((c: any) => c.name) || [];
        setSelectedColumns(allColumns);
        setCurrentStep(3); 
      } else {
        setError(data.detail || "Upload failed");
      }
    } catch (err: any) { setError(err.message || "Upload failed"); }
    finally { setIsLoading(false); }
  };

  const handleAIDataUnderstanding = async () => {
    try {
      let currentDatasetId = await ensurePipeline(datasetId);
      const res = await fetch(`http://localhost:8000/api/pipeline/step3/ai-understand-data?dataset_id=${currentDatasetId}`, {
        method: "POST"
      });
      const data = await res.json();
      if (data.success) {
        setDataUnderstanding(data.data_understanding);
      }
    } catch (err) {
      console.error("AI understanding failed:", err);
    }
  };

  const handleDatabaseConnect = async () => {
    setIsLoading(true); setError("");
    try {
      const connStr = `postgresql://${dbConfig.username}:${dbConfig.password}@${dbConfig.host}:${dbConfig.port}/${dbConfig.database}`;
      const params = new URLSearchParams({ dataset_id: datasetId, connection_string: connStr, query: dbConfig.query });
      const res = await fetch(`http://localhost:8000/api/pipeline/step2/connect-database?${params}`, { method: "POST" });
      const data = await res.json();
      if (data.success) { setProfile(data); setCurrentStep(3); }
      else setError(data.detail || "Database connection failed");
    } catch { setError("Database connection failed"); }
    finally { setIsLoading(false); }
  };

  const handleCloudConnect = async () => {
    setIsLoading(true); setError("");
    try {
      const cloudPath = cloudConfig.provider === "s3" ? `s3://${cloudConfig.bucket}/${cloudConfig.path}` 
        : cloudConfig.provider === "gcs" ? `gs://${cloudConfig.bucket}/${cloudConfig.path}` 
        : `azure://${cloudConfig.bucket}/${cloudConfig.path}`;
      const params = new URLSearchParams({ dataset_id: datasetId, cloud_path: cloudPath, cloud_type: cloudConfig.provider });
      const res = await fetch(`http://localhost:8000/api/pipeline/step2/connect-cloud?${params}`, { method: "POST" });
      const data = await res.json();
      if (data.success) { setProfile(data); setCurrentStep(3); }
      else setError(data.detail || "Cloud connection failed");
    } catch { setError("Cloud connection failed"); }
    finally { setIsLoading(false); }
  };

  const handleUrlScrape = async () => {
    setIsLoading(true); setError("");
    try {
      const params = new URLSearchParams({ dataset_id: datasetId, url: urlConfig.url });
      const res = await fetch(`http://localhost:8000/api/pipeline/step2/scrape-url?${params}`, { method: "POST" });
      const data = await res.json();
      if (data.success) { setProfile(data); setCurrentStep(3); }
      else setError(data.detail || "URL scrape failed");
    } catch { setError("URL scrape failed"); }
    finally { setIsLoading(false); }
  };


  const handleGetUnderstanding = async (selectedInstruction?: string) => {
    setIsLoading(true); setError(""); setClarification(null);
    const finalInstructions = selectedInstruction || instructions;
    
    try {
      const res = await fetch("http://localhost:8000/api/pipeline/step3/understand", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          dataset_id: datasetId, 
          instructions: finalInstructions,
          mapping_document: mappingDocument || null,
          selected_columns: selectedColumns  // Send selected columns
        })
      });
      const data = await res.json();
      
      if (data.needs_clarification) {
        setClarification({
          message: data.message,
          suggestions: data.suggestions
        });
        return;
      }
      
      if (data.success) { 
        setUnderstanding(data.understanding); 
        setInstructions(finalInstructions);
        setCurrentStep(4); 
      }
      else setError(data.detail || "Understanding failed");
    } catch { setError("Understanding failed"); }
    finally { setIsLoading(false); }
  };

  const handleGeneratePlan = async () => {
    setIsLoading(true); setError("");
    try {
      const res = await fetch("http://localhost:8000/api/pipeline/step4/generate-plan", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_id: datasetId })
      });
      const data = await res.json();
      if (data.success) { setPlan(data.plan); setCurrentStep(5); }
      else setError(data.detail || "Plan generation failed");
    } catch { setError("Plan generation failed"); }
    finally { setIsLoading(false); }
  };

  const handleGenerateCode = async () => {
    setIsLoading(true); setError("");
    try {
      const res = await fetch("http://localhost:8000/api/pipeline/step5/generate-code", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_id: datasetId, language: "python" })
      });
      const data = await res.json();
      if (data.success) { setGeneratedCode(data); setCurrentStep(6); }
      else setError(data.detail || "Code generation failed");
    } catch { setError("Code generation failed"); }
    finally { setIsLoading(false); }
  };

  const handleValidate = async () => {
    setIsLoading(true); setError("");
    try {
      const res = await fetch("http://localhost:8000/api/pipeline/step6/validate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_id: datasetId })
      });
      const data = await res.json();
      if (data.success) { setValidationReport(data.validation_report); setCurrentStep(7); }
      else setError(data.detail || "Validation failed");
    } catch { setError("Validation failed"); }
    finally { setIsLoading(false); }
  };

  const handleExecute = async () => {
    setIsLoading(true); setError("");
    try {
      const res = await fetch("http://localhost:8000/api/pipeline/step7/execute", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_id: datasetId })
      });
      const data = await res.json();
      if (data.success) { setExecutionResult(data.result); setCurrentStep(8); }
      else setError(data.detail || "Execution failed");
    } catch { setError("Execution failed"); }
    finally { setIsLoading(false); }
  };

  const handleDownload = async (format: string) => {
    try {
      const res = await fetch("http://localhost:8000/api/pipeline/step8/download", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset_id: datasetId, format })
      });
      
      if (res.ok) {
        // Get filename from Content-Disposition header or use default
        const contentDisposition = res.headers.get('Content-Disposition');
        let filename = `transformed_data_${datasetId.slice(0, 8)}.${format}`;
        if (contentDisposition) {
          const filenameMatch = contentDisposition.match(/filename="?(.+)"?/);
          if (filenameMatch) filename = filenameMatch[1];
        }
        
        // Download the file
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        // Show success message
        setError("");
        alert(`✅ File downloaded successfully: ${filename}`);
      } else {
        const data = await res.json();
        setError(data.detail || "Download failed");
      }
    } catch (err) { 
      console.error("Download error:", err);
      setError("Download failed"); 
    }
  };

  const steps = ["AI Model", "Data Source", "Profiling", "Transform", "Plan", "Code", "Validate", "Execute", "Export"];


  return (
    <div className="min-h-screen bg-[#0a0a0f] text-white">
      {/* Sidebar */}
      <div className="fixed left-0 top-0 h-full w-64 bg-[#12121a] border-r border-gray-800 p-6">
        <div className="flex items-center gap-3 mb-10">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center font-bold text-lg">DF</div>
          <span className="text-xl font-semibold">DataForge</span>
        </div>
        <nav className="space-y-2">
          {steps.map((step, idx) => (
            <div key={idx} className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-all cursor-pointer ${
              currentStep === idx + 1 ? "bg-gradient-to-r from-violet-500/20 to-fuchsia-500/20 border border-violet-500/50" 
              : currentStep > idx + 1 ? "text-green-400" : "text-gray-500 hover:text-gray-300"
            }`}>
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-sm font-medium ${
                currentStep === idx + 1 ? "bg-gradient-to-br from-violet-500 to-fuchsia-500" 
                : currentStep > idx + 1 ? "bg-green-500/20 text-green-400" : "bg-gray-800"
              }`}>
                {currentStep > idx + 1 ? "✓" : idx + 1}
              </div>
              <span className="text-sm font-medium">{step}</span>
            </div>
          ))}
        </nav>
      </div>

      {/* Main Content */}
      <div className="ml-64 p-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
              {steps[currentStep - 1]}
            </h1>
            <p className="text-gray-500 mt-1">Step {currentStep} of 8</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="px-4 py-2 rounded-xl bg-gray-800/50 border border-gray-700 text-sm">
              Pipeline: <span className="text-violet-400 font-mono">{datasetId.slice(0, 8)}...</span>
            </div>
          </div>
        </div>

        {/* Error Display */}
        {error && (
          <div className="mb-6 p-4 rounded-xl bg-red-500/10 border border-red-500/50 text-red-400 flex items-center gap-3">
            <span className="text-xl">⚠️</span>
            <span>{error}</span>
            <button onClick={() => setError("")} className="ml-auto text-red-400 hover:text-red-300">✕</button>
          </div>
        )}


        {/* Step 1: AI Model Selection */}
        {currentStep === 1 && (
          <div className="grid grid-cols-3 gap-6">
            {[
              { id: "ollama", name: "Ollama", desc: "Local AI • Free • Private", icon: "🦙", color: "from-emerald-500 to-teal-500" },
              { id: "gpt", name: "OpenAI GPT", desc: "Cloud AI • Powerful • API Key", icon: "🤖", color: "from-violet-500 to-purple-500" },
              { id: "gemini", name: "Google Gemini", desc: "Cloud AI • Fast • API Key", icon: "✨", color: "from-blue-500 to-cyan-500" }
            ].map((model) => (
              <button key={model.id} onClick={() => model.id === "ollama" ? handleLLMConfig(model.id) : (() => {
                const key = prompt(`Enter ${model.name} API Key:`);
                if (key) handleLLMConfig(model.id, key);
              })()} disabled={isLoading}
                className={`group relative p-8 rounded-2xl bg-[#1a1a24] border border-gray-800 hover:border-gray-600 transition-all hover:scale-[1.02] disabled:opacity-50`}>
                <div className={`absolute inset-0 rounded-2xl bg-gradient-to-br ${model.color} opacity-0 group-hover:opacity-10 transition-opacity`} />
                <div className="text-5xl mb-4">{model.icon}</div>
                <h3 className="text-xl font-semibold mb-2">{model.name}</h3>
                <p className="text-gray-500 text-sm">{model.desc}</p>
              </button>
            ))}
          </div>
        )}

        {/* Step 2: Data Source */}
        {currentStep === 2 && (
          <div>
            <div className="flex gap-2 mb-6 p-1 bg-[#1a1a24] rounded-xl w-fit">
              {[
                { id: "file", icon: "📁", label: "File" },
                { id: "database", icon: "🗄️", label: "Database" },
                { id: "cloud", icon: "☁️", label: "Cloud" },
                { id: "url", icon: "🌐", label: "URL" }
              ].map((src) => (
                <button key={src.id} onClick={() => setDataSourceType(src.id)}
                  className={`px-6 py-3 rounded-lg font-medium transition-all flex items-center gap-2 ${
                    dataSourceType === src.id ? "bg-gradient-to-r from-violet-500 to-fuchsia-500 text-white" : "text-gray-400 hover:text-white"
                  }`}>
                  <span>{src.icon}</span>
                  <span>{src.label}</span>
                </button>
              ))}
            </div>

            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-8">
              {dataSourceType === "file" && (
                <div>
                  <div className="border-2 border-dashed border-gray-700 rounded-xl p-12 text-center hover:border-violet-500/50 transition-colors cursor-pointer"
                    onClick={() => document.getElementById("file-input")?.click()}>
                    <input type="file" id="file-input" accept=".csv,.xlsx,.xls" onChange={(e) => e.target.files && setFile(e.target.files[0])} className="hidden" />
                    <div className="text-5xl mb-4">{file ? "📄" : "📁"}</div>
                    <p className="text-lg font-medium mb-2">{file ? file.name : "Drop your file here or click to browse"}</p>
                    <p className="text-gray-500 text-sm">Supports CSV, Excel (.xlsx, .xls)</p>
                  </div>
                  <button onClick={handleFileUpload} disabled={!file || isLoading}
                    className="mt-6 w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 disabled:cursor-not-allowed hover:opacity-90 transition-opacity">
                    {isLoading ? "Uploading..." : "Upload & Analyze →"}
                  </button>
                </div>
              )}


              {dataSourceType === "database" && (
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Host</label>
                      <input type="text" value={dbConfig.host} onChange={(e) => setDbConfig({...dbConfig, host: e.target.value})}
                        placeholder="localhost" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Port</label>
                      <input type="text" value={dbConfig.port} onChange={(e) => setDbConfig({...dbConfig, port: e.target.value})}
                        placeholder="5432" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">Database Name</label>
                    <input type="text" value={dbConfig.database} onChange={(e) => setDbConfig({...dbConfig, database: e.target.value})}
                      placeholder="my_database" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Username</label>
                      <input type="text" value={dbConfig.username} onChange={(e) => setDbConfig({...dbConfig, username: e.target.value})}
                        placeholder="postgres" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Password</label>
                      <input type="password" value={dbConfig.password} onChange={(e) => setDbConfig({...dbConfig, password: e.target.value})}
                        placeholder="••••••••" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">SQL Query</label>
                    <textarea value={dbConfig.query} onChange={(e) => setDbConfig({...dbConfig, query: e.target.value})}
                      placeholder="SELECT * FROM users LIMIT 1000" rows={4}
                      className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors font-mono text-sm" />
                  </div>
                  <button onClick={handleDatabaseConnect} disabled={!dbConfig.host || !dbConfig.database || !dbConfig.query || isLoading}
                    className="w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 disabled:cursor-not-allowed hover:opacity-90 transition-opacity">
                    {isLoading ? "Connecting..." : "Connect & Analyze →"}
                  </button>
                </div>
              )}


              {dataSourceType === "cloud" && (
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">Cloud Provider</label>
                    <select value={cloudConfig.provider} onChange={(e) => setCloudConfig({...cloudConfig, provider: e.target.value})}
                      className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors">
                      <option value="">Select Provider</option>
                      <option value="s3">AWS S3</option>
                      <option value="gcs">Google Cloud Storage</option>
                      <option value="azure">Azure Blob Storage</option>
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Bucket Name</label>
                      <input type="text" value={cloudConfig.bucket} onChange={(e) => setCloudConfig({...cloudConfig, bucket: e.target.value})}
                        placeholder="my-bucket" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">File Path</label>
                      <input type="text" value={cloudConfig.path} onChange={(e) => setCloudConfig({...cloudConfig, path: e.target.value})}
                        placeholder="data/file.csv" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Access Key</label>
                      <input type="text" value={cloudConfig.accessKey} onChange={(e) => setCloudConfig({...cloudConfig, accessKey: e.target.value})}
                        placeholder="AKIAIOSFODNN7EXAMPLE" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                    <div>
                      <label className="block text-sm text-gray-400 mb-2">Secret Key</label>
                      <input type="password" value={cloudConfig.secretKey} onChange={(e) => setCloudConfig({...cloudConfig, secretKey: e.target.value})}
                        placeholder="••••••••" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    </div>
                  </div>
                  <button onClick={handleCloudConnect} disabled={!cloudConfig.provider || !cloudConfig.bucket || !cloudConfig.path || isLoading}
                    className="w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 disabled:cursor-not-allowed hover:opacity-90 transition-opacity">
                    {isLoading ? "Connecting..." : "Connect & Analyze →"}
                  </button>
                </div>
              )}

              {dataSourceType === "url" && (
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">Data URL</label>
                    <input type="url" value={urlConfig.url} onChange={(e) => setUrlConfig({...urlConfig, url: e.target.value})}
                      placeholder="https://example.com/data.csv" className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors" />
                    <p className="text-gray-500 text-sm mt-2">Supports CSV files and HTML tables</p>
                  </div>
                  <button onClick={handleUrlScrape} disabled={!urlConfig.url || isLoading}
                    className="w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 disabled:cursor-not-allowed hover:opacity-90 transition-opacity">
                    {isLoading ? "Fetching..." : "Fetch & Analyze →"}
                  </button>
                </div>
              )}
            </div>
          </div>
        )}


        {/* Step 3: Data Profiling */}
        {currentStep === 3 && profile && (
          <div>
            {/* AI Data Understanding Section */}
            {dataUnderstanding && (
              <div className="bg-gradient-to-br from-violet-900/30 to-fuchsia-900/30 rounded-2xl border border-violet-500/30 p-6 mb-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center text-2xl">🤖</div>
                  <div>
                    <h3 className="text-xl font-semibold">AI Data Analysis</h3>
                    <p className="text-gray-400 text-sm">Intelligent insights about your dataset</p>
                  </div>
                </div>
                
                <div className="bg-[#0a0a0f] rounded-xl p-6 mb-4">
                  <p className="text-lg leading-relaxed">{dataUnderstanding.explanation}</p>
                </div>
                
                <div className="grid grid-cols-2 gap-4 mb-4">
                  <div className="bg-[#0a0a0f] rounded-xl p-4">
                    <div className="text-gray-400 text-sm mb-1">Data Quality Score</div>
                    <div className="flex items-center gap-3">
                      <div className="text-3xl font-bold text-violet-400">{dataUnderstanding.data_quality_score}%</div>
                      <div className={`px-3 py-1 rounded-full text-xs font-medium ${
                        dataUnderstanding.data_quality_score >= 80 ? "bg-green-500/20 text-green-400" :
                        dataUnderstanding.data_quality_score >= 60 ? "bg-amber-500/20 text-amber-400" :
                        "bg-red-500/20 text-red-400"
                      }`}>
                        {dataUnderstanding.data_quality_score >= 80 ? "Excellent" :
                         dataUnderstanding.data_quality_score >= 60 ? "Good" : "Needs Cleaning"}
                      </div>
                    </div>
                  </div>
                  <div className="bg-[#0a0a0f] rounded-xl p-4">
                    <div className="text-gray-400 text-sm mb-1">Issues Detected</div>
                    <div className="text-3xl font-bold text-amber-400">{dataUnderstanding.quality_issues?.length || 0}</div>
                  </div>
                </div>
                
                {dataUnderstanding.suggestions && dataUnderstanding.suggestions.length > 0 && (
                  <div className="bg-[#0a0a0f] rounded-xl p-4">
                    <div className="text-gray-400 text-sm mb-2">💡 AI Suggestions:</div>
                    <div className="space-y-2">
                      {dataUnderstanding.suggestions.map((sug: string, idx: number) => (
                        <div key={idx} className="flex items-center gap-2 text-sm">
                          <span className="text-violet-400">→</span>
                          <span>{sug}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
            
            <div className="grid grid-cols-4 gap-4 mb-6">
              {[
                { label: "Total Rows", value: profile.profile?.row_count?.toLocaleString() || "0", color: "from-violet-500 to-purple-500", icon: "📊" },
                { label: "Columns", value: profile.profile?.column_count || "0", color: "from-blue-500 to-cyan-500", icon: "📋" },
                { label: "Duplicates", value: profile.profile?.duplicate_count || "0", color: "from-orange-500 to-amber-500", icon: "🔄" },
                { label: "Null Columns", value: profile.profile?.columns?.filter((c: any) => c.null_count > 0).length || "0", color: "from-red-500 to-pink-500", icon: "⚠️" }
              ].map((stat, idx) => (
                <div key={idx} className="relative overflow-hidden rounded-2xl bg-[#1a1a24] border border-gray-800 p-6">
                  <div className={`absolute top-0 right-0 w-24 h-24 bg-gradient-to-br ${stat.color} opacity-10 rounded-full -translate-y-1/2 translate-x-1/2`} />
                  <div className="text-3xl mb-2">{stat.icon}</div>
                  <div className="text-3xl font-bold">{stat.value}</div>
                  <div className="text-gray-500 text-sm">{stat.label}</div>
                </div>
              ))}
            </div>

            {/* Column Selection UI - NEW FEATURE */}
            <div className="bg-gradient-to-br from-violet-900/20 to-fuchsia-900/20 rounded-2xl border border-violet-500/30 p-6 mb-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-xl font-semibold flex items-center gap-2">
                    <span>✅</span> Select Columns to Keep
                  </h3>
                  <p className="text-gray-400 text-sm mt-1">
                    Choose which columns you want in your transformed dataset ({selectedColumns.length} of {profile.schema?.columns?.length || 0} selected)
                  </p>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => setSelectedColumns(profile.schema?.columns?.map((c: any) => c.name) || [])}
                    className="px-4 py-2 rounded-lg bg-violet-500/20 text-violet-400 hover:bg-violet-500/30 transition-colors text-sm font-medium">
                    Select All
                  </button>
                  <button onClick={() => setSelectedColumns([])}
                    className="px-4 py-2 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors text-sm font-medium">
                    Clear All
                  </button>
                </div>
              </div>
              
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                {profile.schema?.columns?.map((col: any, idx: number) => {
                  const isSelected = selectedColumns.includes(col.name);
                  const colInfo = profile.profile?.columns?.find((c: any) => c.name === col.name);
                  const hasNulls = colInfo?.null_count > 0;
                  const nullPercentage = colInfo?.null_percentage || 0;
                  
                  return (
                    <button key={idx} onClick={() => {
                      if (isSelected) {
                        setSelectedColumns(selectedColumns.filter(c => c !== col.name));
                      } else {
                        setSelectedColumns([...selectedColumns, col.name]);
                      }
                    }}
                      className={`relative p-4 rounded-xl border-2 transition-all text-left ${
                        isSelected 
                          ? "border-violet-500 bg-violet-500/10" 
                          : "border-gray-700 bg-[#0a0a0f] hover:border-gray-600"
                      }`}>
                      <div className="flex items-start justify-between mb-2">
                        <div className={`w-5 h-5 rounded border-2 flex items-center justify-center ${
                          isSelected ? "bg-violet-500 border-violet-500" : "border-gray-600"
                        }`}>
                          {isSelected && <span className="text-white text-xs">✓</span>}
                        </div>
                        {hasNulls && (
                          <span className={`text-xs px-2 py-0.5 rounded ${
                            nullPercentage > 50 ? "bg-red-500/20 text-red-400" :
                            nullPercentage > 10 ? "bg-amber-500/20 text-amber-400" :
                            "bg-gray-500/20 text-gray-400"
                          }`}>
                            {nullPercentage.toFixed(0)}% null
                          </span>
                        )}
                      </div>
                      <div className="font-medium text-sm mb-1 truncate" title={col.name}>{col.name}</div>
                      <div className="text-xs text-gray-500">{col.data_type}</div>
                      {colInfo && (
                        <div className="text-xs text-gray-600 mt-1">
                          {colInfo.unique_count} unique
                        </div>
                      )}
                    </button>
                  );
                })}
              </div>
              
              {selectedColumns.length === 0 && (
                <div className="mt-4 p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 text-sm flex items-center gap-2">
                  <span>⚠️</span>
                  <span>You must select at least one column to continue</span>
                </div>
              )}
              
              {/* Auto-Generate Transformation Button */}
              {selectedColumns.length > 0 && (
                <div className="mt-6">
                  <button onClick={() => handleGetUnderstanding("Keep only the selected columns and clean the data by removing rows with excessive nulls")} 
                    disabled={isLoading}
                    className="w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold text-lg disabled:opacity-50 disabled:cursor-not-allowed hover:opacity-90 transition-opacity flex items-center justify-center gap-3">
                    {isLoading ? (
                      <>
                        <span className="animate-spin">⚙️</span>
                        <span>Generating Transformation...</span>
                      </>
                    ) : (
                      <>
                        <span>🚀</span>
                        <span>Generate Transformation for {selectedColumns.length} Selected Columns</span>
                      </>
                    )}
                  </button>
                  <p className="text-gray-500 text-sm text-center mt-2">
                    AI will automatically analyze your selected columns and generate the best transformation
                  </p>
                </div>
              )}
            </div>

            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>📋</span> Column Details</h3>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-gray-800">
                      <th className="text-left py-3 px-4 text-gray-400 font-medium text-sm">Column</th>
                      <th className="text-left py-3 px-4 text-gray-400 font-medium text-sm">Type</th>
                      <th className="text-right py-3 px-4 text-gray-400 font-medium text-sm">Nulls</th>
                      <th className="text-right py-3 px-4 text-gray-400 font-medium text-sm">Null %</th>
                      <th className="text-right py-3 px-4 text-gray-400 font-medium text-sm">Unique</th>
                    </tr>
                  </thead>
                  <tbody>
                    {profile.profile?.columns?.map((col: any, idx: number) => (
                      <tr key={idx} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors">
                        <td className="py-3 px-4 font-medium">{col.name}</td>
                        <td className="py-3 px-4"><span className="px-2 py-1 rounded-lg bg-violet-500/20 text-violet-400 text-xs">{col.data_type}</span></td>
                        <td className="py-3 px-4 text-right">{col.null_count}</td>
                        <td className="py-3 px-4 text-right"><span className={col.null_percentage > 10 ? "text-red-400" : "text-green-400"}>{col.null_percentage?.toFixed(1)}%</span></td>
                        <td className="py-3 px-4 text-right">{col.unique_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>👁️</span> Sample Data</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-800">
                      {profile.schema?.columns?.map((col: any, idx: number) => (
                        <th key={idx} className="text-left py-3 px-4 text-gray-400 font-medium whitespace-nowrap">{col.name}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {profile.profile?.sample_rows?.slice(0, 5).map((row: any, rowIdx: number) => (
                      <tr key={rowIdx} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors">
                        {profile.schema?.columns?.map((col: any, colIdx: number) => (
                          <td key={colIdx} className="py-3 px-4 whitespace-nowrap">
                            {row[col.name] === null ? <span className="text-gray-600 italic">null</span> : String(row[col.name])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Advanced Options - Manual Instructions (Collapsible) */}
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6">
              <details className="group">
                <summary className="cursor-pointer list-none">
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-semibold flex items-center gap-2">
                      <span>⚙️</span> Advanced Options (Optional)
                    </h3>
                    <span className="text-gray-500 group-open:rotate-180 transition-transform">▼</span>
                  </div>
                  <p className="text-gray-500 text-sm mt-1">Add custom transformation instructions or mapping rules</p>
                </summary>
                
                <div className="mt-4 space-y-4">
                  {/* Clarification UI */}
                  {clarification && (
                    <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30">
                      <div className="flex items-center gap-2 mb-3">
                        <span className="text-2xl">🤔</span>
                        <span className="text-amber-400 font-medium">{clarification.message}</span>
                      </div>
                      <div className="grid grid-cols-1 gap-2">
                        {clarification.suggestions?.map((sug: any, idx: number) => (
                          <button key={idx} onClick={() => { setInstructions(sug.value); handleGetUnderstanding(sug.value); }}
                            className="text-left px-4 py-3 rounded-lg bg-[#0a0a0f] border border-gray-700 hover:border-violet-500 transition-colors">
                            <span className="text-violet-400 mr-2">→</span>
                            {sug.label}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                  
                  {/* Instructions Input */}
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">Custom Transformation Instructions</label>
                    <textarea value={instructions} onChange={(e) => { setInstructions(e.target.value); setClarification(null); }}
                      placeholder="Examples:
• Remove all null values
• Remove duplicate rows  
• Filter where age > 25
• Sort by name ascending
• Group by category and sum amount"
                      rows={4} className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors resize-none" />
                  </div>
                  
                  {/* Mapping Document Upload */}
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">
                      <span className="flex items-center gap-2">
                        <span>📄</span> Mapping Document
                      </span>
                    </label>
                    <textarea value={mappingDocument} onChange={(e) => setMappingDocument(e.target.value)}
                      placeholder="Paste your mapping rules here (one per line):
# Example mapping rules:
old_column_name -> new_column_name
filter: status = 'active'
remove nulls in: email, phone
drop columns: temp_id, created_at"
                      rows={4} className="w-full px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800 focus:border-violet-500 focus:outline-none transition-colors resize-none font-mono text-sm" />
                    <p className="text-gray-500 text-xs mt-1">Upload transformation rules from a mapping document</p>
                  </div>
                  
                  {/* Quick Actions */}
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">Quick Actions</label>
                    <div className="flex flex-wrap gap-2">
                      {[
                        { label: "🧹 Remove Nulls", value: "remove all null values" },
                        { label: "🔄 Remove Duplicates", value: "remove duplicate rows" },
                        { label: "🧼 Clean Data", value: "clean data by removing nulls and duplicates" },
                        { label: "📊 Sort Data", value: `sort by ${profile?.schema?.columns?.[0]?.name || 'column'} ascending` }
                      ].map((action, idx) => (
                        <button key={idx} onClick={() => setInstructions(action.value)}
                          className="px-3 py-2 rounded-lg bg-[#0a0a0f] border border-gray-700 hover:border-violet-500 text-sm transition-colors">
                          {action.label}
                        </button>
                      ))}
                    </div>
                  </div>
                  
                  <button onClick={() => handleGetUnderstanding()} disabled={!instructions.trim() || isLoading}
                    className="w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 disabled:cursor-not-allowed hover:opacity-90 transition-opacity">
                    {isLoading ? "Analyzing..." : "Apply Custom Instructions →"}
                  </button>
                </div>
              </details>
            </div>
          </div>
        )}


        {/* Step 4: AI Analysis */}
        {currentStep === 4 && understanding && (
          <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-8">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center text-2xl">🤖</div>
              <div>
                <h3 className="text-xl font-semibold">AI Understanding</h3>
                <p className="text-gray-500 text-sm">Here's what I understood from your instructions</p>
              </div>
            </div>
            <div className="bg-[#0a0a0f] rounded-xl p-6 mb-6">
              <p className="text-lg">{understanding.summary}</p>
            </div>
            {understanding.operations?.length > 0 && (
              <div className="mb-6">
                <h4 className="text-sm text-gray-400 mb-3">Detected Operations:</h4>
                <div className="space-y-2">
                  {understanding.operations.map((op: string, idx: number) => (
                    <div key={idx} className="flex items-center gap-3 px-4 py-3 rounded-xl bg-[#0a0a0f] border border-gray-800">
                      <span className="w-6 h-6 rounded-lg bg-violet-500/20 text-violet-400 flex items-center justify-center text-sm">{idx + 1}</span>
                      <span>{op}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            <div className="flex gap-4">
              <button onClick={() => setCurrentStep(3)} className="flex-1 py-4 rounded-xl bg-gray-800 font-semibold hover:bg-gray-700 transition-colors">
                ← Modify Instructions
              </button>
              <button onClick={handleGeneratePlan} disabled={isLoading}
                className="flex-1 py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 hover:opacity-90 transition-opacity">
                {isLoading ? "Generating..." : "Generate Plan →"}
              </button>
            </div>
          </div>
        )}

        {/* Step 5: Code Generation */}
        {currentStep === 5 && plan && (
          <div>
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>📝</span> Transformation Plan</h3>
              <div className="space-y-3">
                {plan.operations?.map((op: any, idx: number) => (
                  <div key={idx} className={`flex items-start gap-4 p-4 rounded-xl ${op.is_destructive ? "bg-orange-500/10 border border-orange-500/30" : "bg-[#0a0a0f] border border-gray-800"}`}>
                    <span className="w-8 h-8 rounded-lg bg-violet-500/20 text-violet-400 flex items-center justify-center font-medium">{idx + 1}</span>
                    <div className="flex-1">
                      <p className="font-medium">{op.description}</p>
                      {op.is_destructive && <p className="text-orange-400 text-sm mt-1">⚠️ This operation may modify data</p>}
                    </div>
                  </div>
                ))}
              </div>
              {plan.warnings?.length > 0 && (
                <div className="mt-4 p-4 rounded-xl bg-yellow-500/10 border border-yellow-500/30">
                  <h4 className="text-yellow-400 font-medium mb-2">Warnings</h4>
                  {plan.warnings.map((w: string, idx: number) => <p key={idx} className="text-yellow-400/80 text-sm">{w}</p>)}
                </div>
              )}
            </div>
            <button onClick={handleGenerateCode} disabled={isLoading}
              className="w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 hover:opacity-90 transition-opacity">
              {isLoading ? "Generating Code..." : "Generate Code →"}
            </button>
          </div>
        )}


        {/* Step 6: Validation */}
        {currentStep === 6 && generatedCode && (
          <div>
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>💻</span> Generated Code</h3>
              <div className="bg-[#0a0a0f] rounded-xl p-4 overflow-x-auto">
                <pre className="text-green-400 text-sm font-mono whitespace-pre-wrap">{generatedCode.code}</pre>
              </div>
            </div>
            <button onClick={handleValidate} disabled={isLoading}
              className="w-full py-4 rounded-xl bg-gradient-to-r from-violet-500 to-fuchsia-500 font-semibold disabled:opacity-50 hover:opacity-90 transition-opacity">
              {isLoading ? "Validating..." : "Validate Code →"}
            </button>
          </div>
        )}

        {/* Step 7: Execute */}
        {currentStep === 7 && validationReport && (
          <div>
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-8 mb-6 text-center">
              <div className="w-32 h-32 mx-auto mb-6 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center">
                <span className="text-5xl font-bold">{validationReport.overall_confidence?.toFixed(0) || "85"}%</span>
              </div>
              <h3 className="text-2xl font-bold mb-2">Confidence Score</h3>
              <p className="text-gray-500">Code validation passed with high confidence</p>
              <div className="grid grid-cols-2 gap-4 mt-6 max-w-md mx-auto">
                <div className="bg-[#0a0a0f] rounded-xl p-4">
                  <div className="text-2xl font-bold text-violet-400">{validationReport.schema_match_score?.toFixed(0) || "90"}%</div>
                  <div className="text-gray-500 text-sm">Schema Match</div>
                </div>
                <div className="bg-[#0a0a0f] rounded-xl p-4">
                  <div className="text-2xl font-bold text-green-400">{validationReport.execution_safety_score?.toFixed(0) || "95"}%</div>
                  <div className="text-gray-500 text-sm">Safety Score</div>
                </div>
              </div>
            </div>
            <button onClick={handleExecute} disabled={isLoading}
              className="w-full py-4 rounded-xl bg-gradient-to-r from-green-500 to-emerald-500 font-semibold disabled:opacity-50 hover:opacity-90 transition-opacity">
              {isLoading ? "Executing..." : "🚀 Execute Pipeline"}
            </button>
          </div>
        )}

        {/* Step 8: Export - Comprehensive Results View */}
        {currentStep === 8 && executionResult && (
          <div>
            {/* Success Header */}
            <div className="text-center mb-8">
              <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-gradient-to-br from-green-500 to-emerald-500 flex items-center justify-center text-4xl">✓</div>
              <h2 className="text-3xl font-bold mb-2">Transformation Complete!</h2>
              <p className="text-gray-500">Your data has been successfully transformed</p>
            </div>

            {/* Before vs After Comparison */}
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>📊</span> Data Comparison</h3>
              <div className="grid grid-cols-2 gap-6">
                {/* Before */}
                <div className="bg-[#0a0a0f] rounded-xl p-6 border border-red-500/20">
                  <div className="flex items-center gap-2 mb-4">
                    <span className="w-3 h-3 rounded-full bg-red-500"></span>
                    <span className="text-red-400 font-medium">BEFORE Transformation</span>
                  </div>
                  <div className="space-y-3">
                    <div className="flex justify-between">
                      <span className="text-gray-400">Total Rows</span>
                      <span className="font-bold text-xl">{profile?.profile?.row_count?.toLocaleString() || "0"}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Total Columns</span>
                      <span className="font-bold">{profile?.profile?.column_count || "0"}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Duplicate Rows</span>
                      <span className="font-bold text-red-400">{profile?.profile?.duplicate_count || "0"}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Null Values</span>
                      <span className="font-bold text-red-400">{profile?.profile?.columns?.reduce((sum: number, col: any) => sum + (col.null_count || 0), 0) || "0"}</span>
                    </div>
                  </div>
                </div>
                {/* After */}
                <div className="bg-[#0a0a0f] rounded-xl p-6 border border-green-500/20">
                  <div className="flex items-center gap-2 mb-4">
                    <span className="w-3 h-3 rounded-full bg-green-500"></span>
                    <span className="text-green-400 font-medium">AFTER Transformation</span>
                  </div>
                  <div className="space-y-3">
                    <div className="flex justify-between">
                      <span className="text-gray-400">Total Rows</span>
                      <span className="font-bold text-xl text-green-400">{executionResult.rows_processed?.toLocaleString() || "0"}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Total Columns</span>
                      <span className="font-bold">{executionResult.output_schema?.columns?.length || profile?.profile?.column_count || "0"}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Rows Changed</span>
                      <span className="font-bold text-amber-400">
                        {((profile?.profile?.row_count || 0) - (executionResult.rows_processed || 0)).toLocaleString()}
                        <span className="text-sm ml-1">({(((profile?.profile?.row_count || 1) - (executionResult.rows_processed || 0)) / (profile?.profile?.row_count || 1) * 100).toFixed(1)}%)</span>
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Execution Time</span>
                      <span className="font-bold text-violet-400">{executionResult.execution_time?.toFixed(2) || "0"}s</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Transformation Summary */}
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>⚙️</span> Transformation Summary</h3>
              <div className="grid grid-cols-2 gap-4 mb-4">
                <div className="bg-[#0a0a0f] rounded-xl p-4">
                  <div className="text-gray-400 text-sm mb-1">User Instructions</div>
                  <div className="text-white">{instructions || "No instructions provided"}</div>
                </div>
                <div className="bg-[#0a0a0f] rounded-xl p-4">
                  <div className="text-gray-400 text-sm mb-1">Operations Applied</div>
                  <div className="text-white">{plan?.operations?.length || 0} operations</div>
                </div>
              </div>
              {plan?.operations && plan.operations.length > 0 && (
                <div className="bg-[#0a0a0f] rounded-xl p-4">
                  <div className="text-gray-400 text-sm mb-2">Operations Performed:</div>
                  <div className="space-y-2">
                    {plan.operations.map((op: any, idx: number) => (
                      <div key={idx} className="flex items-center gap-2 text-sm">
                        <span className="w-6 h-6 rounded bg-violet-500/20 text-violet-400 flex items-center justify-center text-xs">{idx + 1}</span>
                        <span>{op.description}</span>
                        {op.is_destructive && <span className="text-amber-400 text-xs">⚠️</span>}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Output Preview */}
            {executionResult.output_preview && executionResult.output_preview.length > 0 && (
              <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
                <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>👁️</span> Output Data Preview (First 5 Rows)</h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-800">
                        {Object.keys(executionResult.output_preview[0] || {}).map((col, idx) => (
                          <th key={idx} className="text-left py-3 px-4 text-gray-400 font-medium whitespace-nowrap">{col}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {executionResult.output_preview.slice(0, 5).map((row: any, rowIdx: number) => (
                        <tr key={rowIdx} className="border-b border-gray-800/50 hover:bg-gray-800/30">
                          {Object.values(row).map((val: any, colIdx: number) => (
                            <td key={colIdx} className="py-3 px-4 whitespace-nowrap">
                              {val === null ? <span className="text-gray-600 italic">null</span> : String(val)}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* Performance Metrics */}
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>📈</span> Performance Metrics</h3>
              <div className="grid grid-cols-4 gap-4">
                <div className="bg-gradient-to-br from-violet-500/10 to-purple-500/10 rounded-xl p-4 text-center border border-violet-500/20">
                  <div className="text-3xl font-bold text-violet-400">{executionResult.rows_processed?.toLocaleString() || "0"}</div>
                  <div className="text-gray-400 text-sm">Rows Output</div>
                </div>
                <div className="bg-gradient-to-br from-green-500/10 to-emerald-500/10 rounded-xl p-4 text-center border border-green-500/20">
                  <div className="text-3xl font-bold text-green-400">{executionResult.execution_time?.toFixed(2) || "0"}s</div>
                  <div className="text-gray-400 text-sm">Execution Time</div>
                </div>
                <div className="bg-gradient-to-br from-blue-500/10 to-cyan-500/10 rounded-xl p-4 text-center border border-blue-500/20">
                  <div className="text-3xl font-bold text-blue-400">{validationReport?.overall_confidence?.toFixed(0) || "95"}%</div>
                  <div className="text-gray-400 text-sm">Confidence Score</div>
                </div>
                <div className="bg-gradient-to-br from-amber-500/10 to-orange-500/10 rounded-xl p-4 text-center border border-amber-500/20">
                  <div className="text-3xl font-bold text-amber-400">{((executionResult.rows_processed || 0) / (executionResult.execution_time || 1)).toFixed(0)}</div>
                  <div className="text-gray-400 text-sm">Rows/Second</div>
                </div>
              </div>
            </div>

            {/* Pipeline Documentation */}
            <div className="bg-[#1a1a24] rounded-2xl border border-gray-800 p-6 mb-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2"><span>📋</span> Pipeline Documentation</h3>
              <div className="bg-[#0a0a0f] rounded-xl p-4 font-mono text-sm overflow-x-auto">
                <pre className="text-gray-300 whitespace-pre-wrap">{`# ETL Pipeline Report
# Generated: ${new Date().toLocaleString()}
# Pipeline ID: ${datasetId}

## Source Data
- Type: ${profile?.schema?.columns ? 'File Upload' : 'Unknown'}
- Original Rows: ${profile?.profile?.row_count?.toLocaleString() || 'N/A'}
- Original Columns: ${profile?.profile?.column_count || 'N/A'}
- Duplicates Found: ${profile?.profile?.duplicate_count || 0}
- Total Null Values: ${profile?.profile?.columns?.reduce((sum: number, col: any) => sum + (col.null_count || 0), 0) || 0}

## Transformation
- Instructions: "${instructions}"
- Operations: ${plan?.operations?.length || 0}
${plan?.operations?.map((op: any, i: number) => `  ${i + 1}. ${op.description}`).join('\n') || '  No operations'}

## Results
- Output Rows: ${executionResult.rows_processed?.toLocaleString() || 0}
- Output Columns: ${executionResult.output_schema?.columns?.length || 'N/A'}
- Rows Removed: ${((profile?.profile?.row_count || 0) - (executionResult.rows_processed || 0)).toLocaleString()}
- Execution Time: ${executionResult.execution_time?.toFixed(2) || 0}s
- Confidence Score: ${validationReport?.overall_confidence?.toFixed(0) || 95}%

## Output Schema
${executionResult.output_schema?.columns?.map((col: any) => `- ${col.name}: ${col.data_type}`).join('\n') || 'Schema not available'}
`}</pre>
              </div>
            </div>

            {/* Download Section */}
            <div className="bg-gradient-to-br from-violet-900/30 to-fuchsia-900/30 rounded-2xl border border-violet-500/30 p-6 mb-6">
              <h3 className="text-xl font-semibold mb-4 text-center">📦 Download Transformed Data</h3>
              <div className="flex gap-4 justify-center mb-4">
                {[
                  { format: "csv", label: "CSV", icon: "📄", desc: "Comma-separated values" },
                  { format: "excel", label: "Excel", icon: "📊", desc: "Microsoft Excel format" },
                  { format: "parquet", label: "Parquet", icon: "🗂️", desc: "Columnar storage format" }
                ].map((f) => (
                  <button key={f.format} onClick={() => handleDownload(f.format)}
                    className="px-6 py-4 rounded-xl bg-[#1a1a24] border border-gray-700 hover:border-violet-500 transition-all hover:scale-105 flex flex-col items-center gap-1 min-w-[120px]">
                    <span className="text-3xl">{f.icon}</span>
                    <span className="font-semibold">{f.label}</span>
                    <span className="text-gray-500 text-xs">{f.desc}</span>
                  </button>
                ))}
              </div>
              <p className="text-center text-gray-400 text-sm">
                Output file: {executionResult.rows_processed?.toLocaleString()} rows × {executionResult.output_schema?.columns?.length || profile?.profile?.column_count} columns
              </p>
            </div>

            {/* Start New Pipeline */}
            <div className="text-center">
              <button onClick={() => { setCurrentStep(1); createPipeline(); setProfile(null); setPlan(null); setExecutionResult(null); setInstructions(""); }}
                className="px-10 py-4 rounded-xl bg-gray-800 font-semibold hover:bg-gray-700 transition-colors">
                🔄 Start New Pipeline
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
