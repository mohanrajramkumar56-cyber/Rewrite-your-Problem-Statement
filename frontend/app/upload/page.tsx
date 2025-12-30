"use client";

import { useState } from "react";

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [profile, setProfile] = useState<any>(null);
  const [error, setError] = useState<string>("");

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setError("");
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a file");
      return;
    }

    setIsUploading(true);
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
      } else {
        setError("Failed to upload and profile file");
      }
    } catch (err) {
      setError("Failed to connect to backend");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800 p-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-4xl font-bold text-gray-900 dark:text-white mb-8">
          Upload Your Data
        </h1>

        {/* Upload Section */}
        {!profile && (
          <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8">
            <div className="border-2 border-dashed border-gray-300 dark:border-gray-600 rounded-lg p-12 text-center">
              <input
                type="file"
                accept=".csv,.xlsx,.xls"
                onChange={handleFileChange}
                className="hidden"
                id="file-upload"
              />
              <label
                htmlFor="file-upload"
                className="cursor-pointer flex flex-col items-center"
              >
                <svg
                  className="w-16 h-16 text-gray-400 mb-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                  />
                </svg>
                <span className="text-lg font-medium text-gray-700 dark:text-gray-300">
                  {file ? file.name : "Click to upload CSV or Excel file"}
                </span>
              </label>
            </div>

            {error && (
              <div className="mt-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                <p className="text-red-600 dark:text-red-400">{error}</p>
              </div>
            )}

            <button
              onClick={handleUpload}
              disabled={!file || isUploading}
              className="mt-6 w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-6 rounded-lg transition-colors"
            >
              {isUploading ? "Uploading & Profiling..." : "Upload & Profile Data"}
            </button>
          </div>
        )}

        {/* Profile Results */}
        {profile && (
          <div className="space-y-6">
            <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-xl p-8">
              <h2 className="text-2xl font-semibold text-gray-900 dark:text-white mb-6">
                Data Profile
              </h2>

              <div className="grid grid-cols-3 gap-4 mb-6">
                <div className="bg-blue-50 dark:bg-blue-900/20 p-4 rounded-lg">
                  <p className="text-sm text-gray-600 dark:text-gray-400">Total Rows</p>
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">
                    {profile.profile.row_count.toLocaleString()}
                  </p>
                </div>
                <div className="bg-green-50 dark:bg-green-900/20 p-4 rounded-lg">
                  <p className="text-sm text-gray-600 dark:text-gray-400">Columns</p>
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">
                    {profile.profile.column_count}
                  </p>
                </div>
                <div className="bg-yellow-50 dark:bg-yellow-900/20 p-4 rounded-lg">
                  <p className="text-sm text-gray-600 dark:text-gray-400">Duplicates</p>
                  <p className="text-2xl font-bold text-gray-900 dark:text-white">
                    {profile.profile.duplicate_percentage.toFixed(1)}%
                  </p>
                </div>
              </div>

              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                Column Details
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 dark:bg-gray-700">
                    <tr>
                      <th className="px-4 py-2 text-left">Column</th>
                      <th className="px-4 py-2 text-left">Type</th>
                      <th className="px-4 py-2 text-left">Null %</th>
                      <th className="px-4 py-2 text-left">Unique</th>
                    </tr>
                  </thead>
                  <tbody>
                    {profile.profile.columns.map((col: any, idx: number) => (
                      <tr
                        key={idx}
                        className={`border-b dark:border-gray-700 ${
                          col.null_percentage > 20 ? "bg-red-50 dark:bg-red-900/10" : ""
                        }`}
                      >
                        <td className="px-4 py-2 font-medium">{col.name}</td>
                        <td className="px-4 py-2 text-gray-600 dark:text-gray-400">
                          {col.data_type}
                        </td>
                        <td className="px-4 py-2">
                          <span
                            className={`${
                              col.null_percentage > 20
                                ? "text-red-600 font-semibold"
                                : "text-gray-600 dark:text-gray-400"
                            }`}
                          >
                            {col.null_percentage.toFixed(1)}%
                          </span>
                        </td>
                        <td className="px-4 py-2 text-gray-600 dark:text-gray-400">
                          {col.unique_count.toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mt-6 mb-4">
                Sample Data
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 dark:bg-gray-700">
                    <tr>
                      {Object.keys(profile.profile.sample_rows[0] || {}).map((key) => (
                        <th key={key} className="px-4 py-2 text-left">
                          {key}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {profile.profile.sample_rows.map((row: any, idx: number) => (
                      <tr key={idx} className="border-b dark:border-gray-700">
                        {Object.values(row).map((val: any, vidx: number) => (
                          <td key={vidx} className="px-4 py-2 text-gray-600 dark:text-gray-400">
                            {String(val)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <button
                onClick={() => setProfile(null)}
                className="mt-6 bg-gray-600 hover:bg-gray-700 text-white font-semibold py-2 px-6 rounded-lg transition-colors"
              >
                Upload Different File
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
