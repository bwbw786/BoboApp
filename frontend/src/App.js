import React, { useState, useEffect } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  // State Management
  const [currentPage, setCurrentPage] = useState(1);
  const [files, setFiles] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [humanLanguage, setHumanLanguage] = useState("ar");
  const [programmingLanguage, setProgrammingLanguage] = useState("python");
  const [humanText, setHumanText] = useState("");
  const [generatedCode, setGeneratedCode] = useState("");
  const [executionResult, setExecutionResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [mergeFileName, setMergeFileName] = useState("");
  const [showSettings, setShowSettings] = useState(false);
  const [availableLanguages, setAvailableLanguages] = useState({
    human_languages: [],
    programming_languages: []
  });

  // Load initial data
  useEffect(() => {
    loadFiles();
    loadLanguages();
  }, []);

  const loadFiles = async () => {
    try {
      const response = await axios.get(`${API}/files`);
      setFiles(response.data);
    } catch (error) {
      console.error("Error loading files:", error);
    }
  };

  const loadLanguages = async () => {
    try {
      const response = await axios.get(`${API}/languages`);
      setAvailableLanguages(response.data);
    } catch (error) {
      console.error("Error loading languages:", error);
    }
  };

  // File Management Functions
  const createNewFile = async () => {
    const fileName = prompt("أدخل اسم الملف الجديد:");
    if (fileName) {
      try {
        const response = await axios.post(`${API}/files`, {
          name: fileName,
          content: "",
          language: programmingLanguage
        });
        setFiles([...files, response.data]);
        setSelectedFile(response.data);
      } catch (error) {
        console.error("Error creating file:", error);
      }
    }
  };

  const saveFile = async (fileId, content) => {
    try {
      await axios.put(`${API}/files/${fileId}`, {
        content: content
      });
      loadFiles();
    } catch (error) {
      console.error("Error saving file:", error);
    }
  };

  const mergeFiles = async () => {
    if (!mergeFileName || files.length === 0) return;
    
    try {
      const fileIds = files.map(f => f.id);
      const response = await axios.post(`${API}/files/merge`, {
        file_ids: fileIds,
        output_filename: mergeFileName
      });
      setFiles([...files, response.data]);
      setMergeFileName("");
      alert("تم دمج الملفات بنجاح!");
    } catch (error) {
      console.error("Error merging files:", error);
    }
  };

  // Translation Functions
  const translateToCode = async () => {
    if (!humanText.trim()) return;
    
    setIsLoading(true);
    try {
      const response = await axios.post(`${API}/translate`, {
        text: humanText,
        source_language: "human",
        target_language: programmingLanguage,
        human_language: humanLanguage
      });
      setGeneratedCode(response.data.translated_text);
      setCurrentPage(2);
    } catch (error) {
      console.error("Error translating to code:", error);
      alert("خطأ في الترجمة. حاول مرة أخرى.");
    } finally {
      setIsLoading(false);
    }
  };

  const translateToHuman = async () => {
    if (!generatedCode.trim()) return;
    
    setIsLoading(true);
    try {
      const response = await axios.post(`${API}/translate`, {
        text: generatedCode,
        source_language: programmingLanguage,
        target_language: "human",
        human_language: humanLanguage
      });
      setHumanText(response.data.translated_text);
      setCurrentPage(1);
    } catch (error) {
      console.error("Error translating to human:", error);
      alert("خطأ في الترجمة. حاول مرة أخرى.");
    } finally {
      setIsLoading(false);
    }
  };

  // Code Execution
  const executeCode = async () => {
    if (!generatedCode.trim()) return;
    
    setIsLoading(true);
    try {
      const response = await axios.post(`${API}/execute`, {
        code: generatedCode,
        language: programmingLanguage
      });
      setExecutionResult(response.data);
      setCurrentPage(3);
    } catch (error) {
      console.error("Error executing code:", error);
      alert("خطأ في تنفيذ الكود. حاول مرة أخرى.");
    } finally {
      setIsLoading(false);
    }
  };

  // Syntax Highlighting Helper
  const getSyntaxHighlightedCode = (code) => {
    if (!code) return "";
    
    // Simple syntax highlighting
    let highlighted = code
      .replace(/\b(def|class|if|else|elif|for|while|try|except|import|from|return|print)\b/g, '<span class="keyword">$1</span>')
      .replace(/\b(\d+\.?\d*)\b/g, '<span class="number">$1</span>')
      .replace(/(["'])((?:(?!\1)[^\\]|\\.)*)(\1)/g, '<span class="string">$1$2$3</span>')
      .replace(/#.*$/gm, '<span class="comment">$&</span>');
    
    return highlighted;
  };

  // Language Selection Component
  const LanguageSelector = () => (
    <div className="language-selector">
      <div className="language-buttons">
        <button 
          className={`lang-btn ${humanLanguage ? 'active' : ''}`}
          onClick={() => setShowSettings(!showSettings)}
        >
          H ({humanLanguage.toUpperCase()})
        </button>
        <button 
          className={`lang-btn ${programmingLanguage ? 'active' : ''}`}
          onClick={() => setShowSettings(!showSettings)}
        >
          P ({programmingLanguage.toUpperCase()})
        </button>
      </div>
      
      {showSettings && (
        <div className="settings-dropdown">
          <div className="language-options">
            <div>
              <h4>لغات البشر:</h4>
              <select value={humanLanguage} onChange={(e) => setHumanLanguage(e.target.value)}>
                {availableLanguages.human_languages.map(lang => (
                  <option key={lang} value={lang}>{lang.toUpperCase()}</option>
                ))}
              </select>
            </div>
            <div>
              <h4>لغات البرمجة:</h4>
              <select value={programmingLanguage} onChange={(e) => setProgrammingLanguage(e.target.value)}>
                {availableLanguages.programming_languages.map(lang => (
                  <option key={lang} value={lang}>{lang.toUpperCase()}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="team-info">
            <a href="https://www.instagram.com/thunderclaw40?igsh=NDV5cWoybWdtOWY5" target="_blank" rel="noopener noreferrer">
              📸 Thunder Claw Team
            </a>
          </div>
        </div>
      )}
    </div>
  );

  // File Tree Component
  const FileTree = () => (
    <div className="file-tree">
      <div className="file-header">
        <span>الملفات</span>
        <button className="new-btn" onClick={createNewFile}>
          New <span className="plus-btn">+</span>
        </button>
        <button className="settings-btn" onClick={() => setShowSettings(!showSettings)}>
          ⋯
        </button>
      </div>
      
      <div className="merge-section">
        <input
          type="text"
          placeholder="اسم ملف الدمج"
          value={mergeFileName}
          onChange={(e) => setMergeFileName(e.target.value)}
          className="merge-input"
        />
        {mergeFileName && (
          <button onClick={mergeFiles} className="merge-btn">دمج</button>
        )}
      </div>
      
      <div className="files-list">
        {files.map(file => (
          <div
            key={file.id}
            className={`file-item ${selectedFile?.id === file.id ? 'selected' : ''}`}
            onClick={() => setSelectedFile(file)}
          >
            📄 {file.name}
          </div>
        ))}
      </div>
    </div>
  );

  // Page Navigation
  const PageNavigation = () => (
    <div className="page-navigation">
      <button 
        className={`nav-btn ${currentPage === 1 ? 'active' : ''}`}
        onClick={() => setCurrentPage(1)}
      >
        1
      </button>
      <button 
        className={`nav-btn ${currentPage === 2 ? 'active' : ''}`}
        onClick={() => setCurrentPage(2)}
      >
        2
      </button>
      <button 
        className={`nav-btn ${currentPage === 3 ? 'active' : ''}`}
        onClick={() => setCurrentPage(3)}
      >
        3
      </button>
    </div>
  );

  // Page Content Renderer
  const renderPageContent = () => {
    switch(currentPage) {
      case 1:
        return (
          <div className="page-content">
            <h2>الصفحة الأولى - لغة البشر</h2>
            <textarea
              value={humanText}
              onChange={(e) => setHumanText(e.target.value)}
              placeholder="اكتب وصفاً بلغة البشر للكود الذي تريده..."
              className="human-text-area"
            />
            <div className="action-buttons">
              <button 
                onClick={translateToCode} 
                disabled={!humanText.trim() || isLoading}
                className="translate-btn"
              >
                {isLoading ? "جاري التحويل..." : "تحويل إلى كود →"}
              </button>
            </div>
          </div>
        );
      
      case 2:
        return (
          <div className="page-content">
            <h2>الصفحة الثانية - الكود</h2>
            <div className="code-editor">
              <textarea
                value={generatedCode}
                onChange={(e) => setGeneratedCode(e.target.value)}
                placeholder="الكود المُولد سيظهر هنا..."
                className="code-textarea"
              />
            </div>
            <div className="action-buttons">
              <button 
                onClick={translateToHuman} 
                disabled={!generatedCode.trim() || isLoading}
                className="translate-btn"
              >
                ← ترجمة إلى لغة البشر
              </button>
              <button 
                onClick={executeCode} 
                disabled={!generatedCode.trim() || isLoading}
                className="run-btn"
              >
                {isLoading ? "جاري التنفيذ..." : "تشغيل ▶"}
              </button>
            </div>
          </div>
        );
      
      case 3:
        return (
          <div className="page-content">
            <h2>الصفحة الثالثة - نتائج التنفيذ</h2>
            <div className="execution-results">
              {executionResult ? (
                <div>
                  <div className={`result-status ${executionResult.success ? 'success' : 'error'}`}>
                    {executionResult.success ? "✅ تم التنفيذ بنجاح" : "❌ فشل التنفيذ"}
                  </div>
                  
                  {executionResult.output && (
                    <div className="output-section">
                      <h4>المخرجات:</h4>
                      <pre className="output-text">{executionResult.output}</pre>
                    </div>
                  )}
                  
                  {executionResult.error && (
                    <div className="error-section">
                      <h4>الأخطاء:</h4>
                      <pre className="error-text">{executionResult.error}</pre>
                    </div>
                  )}
                </div>
              ) : (
                <div className="no-results">
                  لا توجد نتائج بعد. قم بتشغيل الكود من الصفحة الثانية.
                </div>
              )}
            </div>
            <div className="action-buttons">
              <button 
                onClick={() => setCurrentPage(2)}
                className="back-btn"
              >
                ← العودة للكود
              </button>
            </div>
          </div>
        );
      
      default:
        return null;
    }
  };

  return (
    <div className="raython-app">
      <div className="app-header">
        <h1>رايثون+ Python IDE</h1>
        <LanguageSelector />
      </div>
      
      <div className="app-body">
        <div className="sidebar">
          <FileTree />
        </div>
        
        <div className="main-content">
          <PageNavigation />
          {renderPageContent()}
        </div>
      </div>
      
      {isLoading && (
        <div className="loading-overlay">
          <div className="loading-spinner"></div>
          <p>جاري المعالجة...</p>
        </div>
      )}
    </div>
  );
}

export default App;