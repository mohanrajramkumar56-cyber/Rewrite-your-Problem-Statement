"use client";

import { useRouter } from "next/navigation";
import { useState, useEffect } from "react";

export default function LandingPage() {
  const router = useRouter();
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      setMousePosition({ x: e.clientX, y: e.clientY });
    };
    window.addEventListener("mousemove", handleMouseMove);
    return () => window.removeEventListener("mousemove", handleMouseMove);
  }, []);

  return (
    <div className="min-h-screen bg-[#030014] text-white overflow-hidden">
      {/* Animated Background */}
      <div className="fixed inset-0 z-0">
        <div className="absolute inset-0 bg-gradient-to-br from-violet-900/20 via-transparent to-fuchsia-900/20" />
        <div 
          className="absolute w-[800px] h-[800px] rounded-full opacity-30 blur-[120px] transition-all duration-1000"
          style={{
            background: "radial-gradient(circle, rgba(139,92,246,0.4) 0%, rgba(217,70,239,0.2) 50%, transparent 70%)",
            left: mousePosition.x - 400,
            top: mousePosition.y - 400,
          }}
        />
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-violet-600/20 rounded-full blur-[100px] animate-pulse" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-fuchsia-600/20 rounded-full blur-[100px] animate-pulse delay-1000" />
        {/* Grid Pattern */}
        <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:100px_100px]" />
      </div>

      {/* Navigation */}
      <nav className="relative z-50 border-b border-white/5">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center font-bold text-lg shadow-lg shadow-violet-500/25">
                DF
              </div>
              <span className="text-xl font-bold">DataForge</span>
            </div>
            <div className="hidden md:flex items-center gap-8">
              <a href="#features" className="text-gray-400 hover:text-white transition-colors text-sm">Features</a>
              <a href="#workflow" className="text-gray-400 hover:text-white transition-colors text-sm">How It Works</a>
              <a href="#tech" className="text-gray-400 hover:text-white transition-colors text-sm">Technology</a>
            </div>
            <button onClick={() => router.push("/etl")}
              className="px-6 py-2.5 rounded-full bg-gradient-to-r from-violet-600 to-fuchsia-600 font-medium text-sm hover:opacity-90 transition-all hover:shadow-lg hover:shadow-violet-500/25">
              Launch App
            </button>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative z-10 pt-20 pb-32 px-6">
        <div className="max-w-7xl mx-auto text-center">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/5 border border-white/10 mb-8">
            <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
            <span className="text-sm text-gray-300">AI-Powered ETL Platform</span>
          </div>

          {/* Main Heading */}
          <h1 className="text-5xl md:text-7xl font-bold mb-6 leading-tight">
            Transform Data with
            <br />
            <span className="bg-gradient-to-r from-violet-400 via-fuchsia-400 to-pink-400 bg-clip-text text-transparent">
              Natural Language
            </span>
          </h1>

          <p className="text-xl text-gray-400 max-w-2xl mx-auto mb-12">
            No-code ETL automation powered by AI. Just describe your transformation 
            in plain English and watch the magic happen.
          </p>

          {/* CTA Buttons */}
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-20">
            <button onClick={() => router.push("/etl")}
              className="group px-8 py-4 rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 font-semibold text-lg hover:opacity-90 transition-all hover:shadow-2xl hover:shadow-violet-500/30 flex items-center gap-3">
              Start Building Free
              <span className="group-hover:translate-x-1 transition-transform">→</span>
            </button>
            <button className="px-8 py-4 rounded-2xl bg-white/5 border border-white/10 font-semibold text-lg hover:bg-white/10 transition-all flex items-center gap-3">
              <span className="text-2xl">▶</span>
              Watch Demo
            </button>
          </div>

          {/* Stats */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 max-w-4xl mx-auto">
            {[
              { value: "10x", label: "Faster Development" },
              { value: "95%", label: "Code Accuracy" },
              { value: "0", label: "Lines of Code" },
              { value: "8", label: "Step Pipeline" }
            ].map((stat, idx) => (
              <div key={idx} className="text-center">
                <div className="text-4xl font-bold bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">{stat.value}</div>
                <div className="text-gray-500 text-sm mt-1">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="relative z-10 py-32 px-6">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">Powerful Features</h2>
            <p className="text-gray-400 text-lg">Everything you need for enterprise-grade data transformation</p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              { icon: "🤖", title: "AI-Powered", desc: "GPT, Gemini, or local Ollama - choose your AI engine", color: "from-violet-500 to-purple-500" },
              { icon: "⚡", title: "Lightning Fast", desc: "Polars engine processes millions of rows in seconds", color: "from-amber-500 to-orange-500" },
              { icon: "🔗", title: "Multi-Source", desc: "CSV, Excel, Database, Cloud Storage, API, URL", color: "from-blue-500 to-cyan-500" },
              { icon: "🛡️", title: "Validated Code", desc: "Multi-layer validation with 95%+ confidence scoring", color: "from-green-500 to-emerald-500" },
              { icon: "📊", title: "Data Profiling", desc: "Automatic schema detection and quality analysis", color: "from-pink-500 to-rose-500" },
              { icon: "📦", title: "Export Anywhere", desc: "CSV, Excel, Parquet - your data, your format", color: "from-indigo-500 to-violet-500" }
            ].map((feature, idx) => (
              <div key={idx} className="group relative p-8 rounded-3xl bg-white/[0.02] border border-white/5 hover:border-white/10 transition-all hover:bg-white/[0.04]">
                <div className={`absolute inset-0 rounded-3xl bg-gradient-to-br ${feature.color} opacity-0 group-hover:opacity-5 transition-opacity`} />
                <div className="text-4xl mb-4">{feature.icon}</div>
                <h3 className="text-xl font-semibold mb-2">{feature.title}</h3>
                <p className="text-gray-400">{feature.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Workflow Section */}
      <section id="workflow" className="relative z-10 py-32 px-6">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">8-Step Guided Pipeline</h2>
            <p className="text-gray-400 text-lg">From raw data to transformed output in minutes</p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { step: 1, title: "Select AI", desc: "Choose your AI provider", icon: "🤖" },
              { step: 2, title: "Upload Data", desc: "Connect any data source", icon: "📁" },
              { step: 3, title: "Profile", desc: "Auto-analyze your data", icon: "📊" },
              { step: 4, title: "Describe", desc: "Tell AI what you want", icon: "💬" },
              { step: 5, title: "Generate", desc: "AI creates the code", icon: "⚙️" },
              { step: 6, title: "Validate", desc: "Check confidence score", icon: "✅" },
              { step: 7, title: "Execute", desc: "Run transformation", icon: "🚀" },
              { step: 8, title: "Export", desc: "Download results", icon: "📦" }
            ].map((item, idx) => (
              <div key={idx} className="relative group">
                <div className="p-6 rounded-2xl bg-gradient-to-br from-white/[0.03] to-white/[0.01] border border-white/5 hover:border-violet-500/30 transition-all">
                  <div className="flex items-center gap-3 mb-3">
                    <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center text-sm font-bold">
                      {item.step}
                    </div>
                    <span className="text-2xl">{item.icon}</span>
                  </div>
                  <h3 className="font-semibold mb-1">{item.title}</h3>
                  <p className="text-gray-500 text-sm">{item.desc}</p>
                </div>
                {idx < 7 && (
                  <div className="hidden lg:block absolute top-1/2 -right-2 w-4 text-gray-600">→</div>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Tech Stack Section */}
      <section id="tech" className="relative z-10 py-32 px-6">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">Built with Modern Tech</h2>
            <p className="text-gray-400 text-lg">Enterprise-grade technology stack</p>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            {[
              { name: "Polars", desc: "Fast DataFrame", icon: "🐻‍❄️" },
              { name: "DuckDB", desc: "SQL Engine", icon: "🦆" },
              { name: "FastAPI", desc: "Backend API", icon: "⚡" },
              { name: "Next.js", desc: "Frontend", icon: "▲" },
              { name: "OpenAI", desc: "GPT Models", icon: "🤖" },
              { name: "Gemini", desc: "Google AI", icon: "✨" },
              { name: "Ollama", desc: "Local LLM", icon: "🦙" },
              { name: "Python", desc: "Core Engine", icon: "🐍" }
            ].map((tech, idx) => (
              <div key={idx} className="p-6 rounded-2xl bg-white/[0.02] border border-white/5 text-center hover:border-white/10 transition-all">
                <div className="text-3xl mb-2">{tech.icon}</div>
                <div className="font-semibold">{tech.name}</div>
                <div className="text-gray-500 text-sm">{tech.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="relative z-10 py-32 px-6">
        <div className="max-w-4xl mx-auto text-center">
          <div className="p-12 rounded-3xl bg-gradient-to-br from-violet-900/30 to-fuchsia-900/30 border border-white/10">
            <h2 className="text-4xl font-bold mb-4">Ready to Transform Your Data?</h2>
            <p className="text-gray-400 text-lg mb-8">Start building your ETL pipeline in minutes. No credit card required.</p>
            <button onClick={() => router.push("/etl")}
              className="px-10 py-5 rounded-2xl bg-gradient-to-r from-violet-600 to-fuchsia-600 font-semibold text-xl hover:opacity-90 transition-all hover:shadow-2xl hover:shadow-violet-500/30">
              Launch DataForge →
            </button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/5 py-12 px-6">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center font-bold text-sm">DF</div>
            <span className="font-semibold">DataForge</span>
          </div>
          <p className="text-gray-500 text-sm">AI-Powered No-Code ETL Platform • Final Year Project</p>
        </div>
      </footer>
    </div>
  );
}
