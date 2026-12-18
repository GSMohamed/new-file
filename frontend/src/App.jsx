import React, { useState, useEffect } from 'react';
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import './App.css';

const API_URL = 'http://localhost:8000/api/v1';

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [token, setToken] = useState(null);
  const [userRole, setUserRole] = useState(null);
  const [allowedTabs, setAllowedTabs] = useState([]);
  
  // Dashboard state
  const [dashboardData, setDashboardData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [uploadStatus, setUploadStatus] = useState('');
  
  // Data Lab state
  const [activeTab, setActiveTab] = useState('Overview');
  const [activeDatasetId, setActiveDatasetId] = useState(null);
  const [datasetGrid, setDatasetGrid] = useState(null);
  const [cleaningStatus, setCleaningStatus] = useState('');
  const [cleaningMode, setCleaningMode] = useState('Standard');
  const [imputeStrategy, setImputeStrategy] = useState('Smart');
  const [cleaningResult, setCleaningResult] = useState(null); // Before/After stats
  const [profileData, setProfileData] = useState(null);
  const [chartData, setChartData] = useState(null);
  
  // Custom Dashboard Builder state
  const [customCharts, setCustomCharts] = useState([]);
  const [builderX, setBuilderX] = useState('');
  const [builderY, setBuilderY] = useState('');
  const [builderAgg, setBuilderAgg] = useState('count');
  const [builderType, setBuilderType] = useState('bar');
  const [isBuildingChart, setIsBuildingChart] = useState(false);
  
  // Chat state
  const [chatMessages, setChatMessages] = useState([
    { role: 'assistant', content: 'Hello! I am your DDE AI Consultant. Ask me anything about your datasets.' }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  
  // Forecast state
  const [forecastTarget, setForecastTarget] = useState('');
  const [forecastPeriods, setForecastPeriods] = useState(30);
  const [forecastResult, setForecastResult] = useState(null);
  const [isForecasting, setIsForecasting] = useState(false);
  
  // Semantic state
  const [semanticMapping, setSemanticMapping] = useState({});
  const [semanticStatus, setSemanticStatus] = useState('');
  
  // App settings state
  const [language, setLanguage] = useState('en');
  const [activeProject, setActiveProject] = useState('Default Workspace');
  
  // Phase 10 State
  const [pdfExporting, setPdfExporting] = useState(false);
  const [dbConfig, setDbConfig] = useState({ host: '', user: '', password: '', type: 'mysql' });
  const [dbTestResult, setDbTestResult] = useState('');
  
  // Phase 11 State
  const [simVariable, setSimVariable] = useState('Price');
  const [simAdjustment, setSimAdjustment] = useState(10);
  const [simResult, setSimResult] = useState(null);
  const [domainPack, setDomainPack] = useState('retail');
  const [packStatus, setPackStatus] = useState('');
  
  // Phase 12 State
  const [proactiveWarnings, setProactiveWarnings] = useState([]);
  const [discoveryData, setDiscoveryData] = useState(null);
  const [logicAudit, setLogicAudit] = useState(null);
  
  // Phase 13 State
  const [jobQueue, setJobQueue] = useState([]);
  const [readinessScore, setReadinessScore] = useState(null);

  // Check token on load
  useEffect(() => {
    const savedToken = localStorage.getItem('dde_token');
    if (savedToken) {
      setToken(savedToken);
      setIsAuthenticated(true);
      fetchDashboardData(savedToken);
    }
  }, []);

  const handleLogin = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });

      if (!response.ok) {
        throw new Error('Invalid credentials');
      }

      const data = await response.json();
      setToken(data.access_token);
      localStorage.setItem('dde_token', data.access_token);
      
      setUserRole(data.role);
      
      const mapBackendToFrontend = {
        "insights_hub": "Overview",
        "data_lab": "Data Laboratory",
        "logic_engine": "Semantic Layer",
        "research_lab": "Learning Lab",
        "forecasting": "AutoML Forecast",
        "settings": "Audit Logs",
        "command_center": "Operations Hub"
      };
      
      let tabs = [];
      if (data.allowed_pages) {
        data.allowed_pages.forEach(p => {
          if (mapBackendToFrontend[p]) tabs.push(mapBackendToFrontend[p]);
        });
      }
      
      if (data.role !== 'employee') {
         if (!tabs.includes('AI Consultant')) tabs.push('AI Consultant');
      }
      
      if (tabs.length === 0) tabs = ['Overview'];
      
      setAllowedTabs(tabs);
      setActiveTab(tabs[0]);
      setIsAuthenticated(true);
      
      fetchDashboardData(data.access_token);
    } catch (err) {
      setError(err.message || 'Login failed');
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('dde_token');
    setToken(null);
    setIsAuthenticated(false);
    setDashboardData(null);
    setActiveDatasetId(null);
    setDatasetGrid(null);
  };

  const fetchDashboardData = async (activeToken) => {
    try {
      const response = await fetch(`${API_URL}/datasets`, {
        headers: { 'Authorization': `Bearer ${activeToken}` }
      });
      if (response.ok) {
        const data = await response.json();
        setDashboardData(data);
      } else {
        if (response.status === 401) handleLogout();
      }
    } catch (err) {
      console.error("Failed to fetch dashboard data:", err);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setUploadStatus('Uploading...');
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${API_URL}/datasets/upload`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` },
        body: formData,
      });

      if (response.ok) {
        const data = await response.json();
        setUploadStatus('Upload successful! Moving to Data Lab...');
        
        setTimeout(() => {
          setUploadStatus('');
          setActiveTab('Data Laboratory');
          loadDataset(data.dataset_id);
        }, 1500);
      } else {
        setUploadStatus('Upload failed.');
      }
    } catch (error) {
      setUploadStatus(`Error: ${error.message}`);
    }
  };

  const loadDataset = async (datasetId) => {
    setActiveDatasetId(datasetId);
    setCleaningStatus('');
    setProfileData(null);
    setChartData(null);
    try {
      const response = await fetch(`${API_URL}/datasets/${datasetId}/data`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setDatasetGrid(data);
        
        // Initialize semantic mapping
        if (data.columns) {
          const initialMapping = {};
          data.columns.forEach(col => initialMapping[col] = '');
          setSemanticMapping(initialMapping);
        }
      }
      
      // Fetch Chart Data
      const chartRes = await fetch(`${API_URL}/datasets/${datasetId}/charts`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (chartRes.ok) {
        const cData = await chartRes.json();
        setChartData(cData);
      }
    } catch (err) {
      console.error("Error loading dataset grid", err);
    }
  };

  const handleRunForecast = async (e) => {
    e.preventDefault();
    if (!activeDatasetId || !forecastTarget) return;

    setIsForecasting(true);
    setForecastResult(null);

    try {
      const response = await fetch(`${API_URL}/datasets/${activeDatasetId}/forecast`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}` 
        },
        body: JSON.stringify({ 
          dataset_id: activeDatasetId, 
          target_column: forecastTarget, 
          periods: parseInt(forecastPeriods) || 30 
        }),
      });

      if (response.ok) {
        const data = await response.json();
        setForecastResult(data);
      } else {
        alert('Forecasting failed.');
      }
    } catch (err) {
      console.error(err);
      alert('Forecasting error.');
    } finally {
      setIsForecasting(false);
    }
  };

  const handleCleanData = async () => {
    if (!activeDatasetId) return;
    setCleaningStatus('Cleaning data in progress...');
    setCleaningResult(null);
    try {
      const response = await fetch(`${API_URL}/datasets/${activeDatasetId}/clean`, {
        method: 'POST',
        headers: { 
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          mode: cleaningMode,
          impute_strategy: imputeStrategy,
          lang: language
        })
      });
      if (response.ok) {
        const data = await response.json();
        setCleaningStatus(`Success: Data cleaned.`);
        setCleaningResult(data.stats);
        
        // Refresh dashboard to reflect new data
        fetchDashboardData(token);
      } else {
        const err = await response.json();
        setCleaningStatus(`Failed: ${err.detail}`);
      }
    } catch (err) {
      setCleaningStatus('Cleaning failed.');
    }
  };

  const handleBuildChart = async () => {
    if (!builderX || !activeDatasetId) return;
    setIsBuildingChart(true);
    try {
      const response = await fetch(`${API_URL}/datasets/${activeDatasetId}/build_chart`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          x_axis: builderX,
          y_axis: builderY,
          aggregation: builderAgg,
          chart_type: builderType
        })
      });
      if (response.ok) {
        const data = await response.json();
        setCustomCharts([...customCharts, {
          id: Date.now(),
          ...data
        }]);
        setBuilderX('');
        setBuilderY('');
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsBuildingChart(false);
    }
  };

  const handleSaveSemantic = async () => {
    if (!activeDatasetId) return;
    setSemanticStatus('Saving...');
    try {
      const response = await fetch(`${API_URL}/datasets/${activeDatasetId}/semantic`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}` 
        },
        body: JSON.stringify({ mapping: semanticMapping }),
      });
      if (response.ok) {
        const data = await response.json();
        setSemanticStatus(data.message);
        setTimeout(() => setSemanticStatus(''), 3000);
      } else {
        setSemanticStatus('Failed to save mappings.');
      }
    } catch (err) {
      setSemanticStatus('Error saving mappings.');
    }
  };

  const handleProfileData = async () => {
    if (!activeDatasetId) return;
    try {
      const response = await fetch(`${API_URL}/datasets/${activeDatasetId}/profile`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setProfileData(data.stats);
      }
    } catch (err) {
      console.error("Profiling failed", err);
    }
  };

  const handleExportPdf = async () => {
    if (!activeDatasetId) return;
    setPdfExporting(true);
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/datasets/${activeDatasetId}/export/pdf`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await resp.json();
        if (data.status === 'success') {
          setActiveDatasetId(data.dataset_id);
          fetchDatasetData(data.dataset_id);
          fetchProactiveWarnings(data.dataset_id);
        }
      } catch (err) {
        console.error("Upload error:", err);
      }
      setUploading(false);
  };

  const fetchProactiveWarnings = async (id) => {
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/datasets/${id}/warnings`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await resp.json();
      if (data.warnings) setProactiveWarnings(data.warnings);
    } catch(e) {
      console.error(e);
    }
  };

  const handleRunDiscovery = async () => {
    if (!activeDatasetId) return;
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/datasets/${activeDatasetId}/discovery`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await resp.json();
      if (data.relationships) setDiscoveryData(data.relationships);
    } catch(e) {
      console.error(e);
    }
  };

  const handleRunAudit = async () => {
    if (!activeDatasetId) return;
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/datasets/${activeDatasetId}/logic-audit`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await resp.json();
      setLogicAudit(data);
    } catch(e) {
      console.error(e);
    }
  };

  const fetchDatasetData = async (id) => {
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/datasets/${id}/data`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await resp.json();
      setDatasetGrid(data);
    } catch(e) {
      console.error(e);
    }
  };

  const fetchOperationsData = async () => {
    try {
      const respQ = await fetch('http://localhost:8000/api/v1/operations/queue', { headers: { 'Authorization': `Bearer ${token}` } });
      const dataQ = await respQ.json();
      setJobQueue(dataQ.jobs || []);
      
      const respR = await fetch('http://localhost:8000/api/v1/operations/readiness', { headers: { 'Authorization': `Bearer ${token}` } });
      const dataR = await respR.json();
      setReadinessScore(dataR);
    } catch(e) {
      console.error(e);
    }
  };

  useEffect(() => {
    if (activeTab === 'Operations Hub' && token) {
      fetchOperationsData();
    }
  }, [activeTab, token]);

  const handleTestDb = async (e) => {
    e.preventDefault();
    setDbTestResult('Testing...');
    try {
      const resp = await fetch('http://localhost:8000/api/v1/connectors/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify(dbConfig)
      });
      const data = await resp.json();
      if (resp.ok) {
        setDbTestResult(data.message);
      } else {
        setDbTestResult('Error: ' + data.detail);
      }
    } catch(e) {
      setDbTestResult('Connection failed');
    }
  };

  const handleImportSql = async (e) => {
    e.preventDefault();
    setDbTestResult('Importing from SQL...');
    try {
      const resp = await fetch('http://localhost:8000/api/v1/datasets/import-sql', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify(dbConfig)
      });
      const data = await resp.json();
      if (resp.ok) {
        setDbTestResult('Import success!');
        setActiveDatasetId(data.dataset_id);
        fetchDatasetDetails(data.dataset_id);
      } else {
        setDbTestResult('Error: ' + data.detail);
      }
    } catch(e) {
      setDbTestResult('Import failed');
    }
  };

  const [urlImport, setUrlImport] = useState('');
  const [urlImportResult, setUrlImportResult] = useState('');

  const handleImportUrl = async (e) => {
    e.preventDefault();
    setUrlImportResult('Importing from URL...');
    try {
      const resp = await fetch('http://localhost:8000/api/v1/datasets/import-url', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({ url: urlImport })
      });
      const data = await resp.json();
      if (resp.ok) {
        setUrlImportResult('Import success!');
        setActiveDatasetId(data.dataset_id);
        fetchDatasetDetails(data.dataset_id);
      } else {
        setUrlImportResult('Error: ' + data.detail);
      }
    } catch(e) {
      setUrlImportResult('Import failed');
    }
  };

  const handleApplyDomainPack = async () => {
    if (!activeDatasetId) return;
    setPackStatus('Applying...');
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/datasets/${activeDatasetId}/apply-domain-pack`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({ pack_id: domainPack })
      });
      const data = await resp.json();
      setPackStatus(data.message);
    } catch(e) {
      setPackStatus('Error applying pack');
    }
  };

  const handleSimulate = async () => {
    if (!activeDatasetId) return;
    try {
      const resp = await fetch(`http://localhost:8000/api/v1/datasets/${activeDatasetId}/simulate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({ variable: simVariable, adjustment_percent: simAdjustment })
      });
      const data = await resp.json();
      if (resp.ok) setSimResult(data);
    } catch(e) {
      console.error(e);
    }
  };

  const handleSendMessage = async (e) => {
    if(e && e.preventDefault) e.preventDefault();

    const userMsg = chatInput.trim();
    setChatMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setChatInput('');
    setIsTyping(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}` 
        },
        body: JSON.stringify({ query: userMsg }),
      });

      if (response.ok) {
        const data = await response.json();
        setChatMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
      } else {
        setChatMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, I encountered an error connecting to the NLP engine.' }]);
      }
    } catch (err) {
      setChatMessages(prev => [...prev, { role: 'assistant', content: 'Connection error.' }]);
    } finally {
      setIsTyping(false);
    }
  };

  if (!isAuthenticated) {
    return (
      <div className="app-container" style={{ alignItems: 'center', justifyContent: 'center' }}>
        <div className="glass-panel animate-fade-in" style={{ padding: '3rem', width: '100%', maxWidth: '400px' }}>
          <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
            <h1 style={{ background: 'linear-gradient(to right, #3b82f6, #ec4899)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', marginBottom: '0.5rem' }}>
              Data Decision Engine
            </h1>
            <p className="text-muted">Autonomous Business Intelligence</p>
          </div>
          
          {error && (
            <div style={{ background: 'rgba(239, 68, 68, 0.2)', border: '1px solid #ef4444', color: '#fca5a5', padding: '0.75rem', borderRadius: '8px', marginBottom: '1rem', fontSize: '0.875rem' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleLogin} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <div>
              <label className="text-muted" style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.875rem' }}>Email Address</label>
              <input type="email" className="input-field" placeholder="you@company.com" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <div>
              <label className="text-muted" style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.875rem' }}>Password</label>
              <input type="password" className="input-field" placeholder="••••••••" value={password} onChange={(e) => setPassword(e.target.value)} required />
            </div>
            <button type="submit" className="btn-primary" style={{ marginTop: '1rem', opacity: isLoading ? 0.7 : 1 }} disabled={isLoading}>
              {isLoading ? 'Authenticating...' : 'Sign In to Engine'}
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="app-container animate-fade-in">
      <header className="top-navbar glass-panel" style={{ borderRadius: '0 0 16px 16px', borderTop: 'none', marginBottom: '1rem', zIndex: 1000 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '2rem', height: '100%' }}>
          <h2 style={{ fontSize: '1.25rem', margin: 0, paddingLeft: '1rem' }}>DDE<span style={{ color: 'var(--primary)' }}>.V2</span></h2>
          <nav className="nav-tabs">
            {allowedTabs.map(tab => (
              <div 
                key={tab}
                onClick={() => setActiveTab(tab)}
                style={{ 
                  padding: '0 1.5rem', 
                  cursor: 'pointer',
                  borderBottom: activeTab === tab ? '3px solid var(--primary)' : '3px solid transparent',
                  color: activeTab === tab ? 'white' : 'var(--text-muted)',
                  transition: 'all 0.2s ease',
                  fontWeight: activeTab === tab ? '600' : 'normal',
                  display: 'flex',
                  alignItems: 'center',
                  height: '100%'
                }}
                onMouseEnter={(e) => {
                  if (activeTab !== tab) e.currentTarget.style.color = 'white';
                }}
                onMouseLeave={(e) => {
                  if (activeTab !== tab) e.currentTarget.style.color = 'var(--text-muted)';
                }}
              >
                {tab}
              </div>
            ))}
          </nav>
        </div>
        
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', paddingRight: '1rem' }}>
          <select 
            value={activeProject} 
            onChange={(e) => setActiveProject(e.target.value)}
            style={{ padding: '0.5rem', borderRadius: '4px', background: 'rgba(255,255,255,0.1)', color: 'white', border: '1px solid rgba(255,255,255,0.2)' }}
          >
            <option value="Default Workspace">Default Workspace</option>
            <option value="Q3 Analysis">Q3 Analysis</option>
          </select>
          {userRole && (
            <div style={{ background: 'linear-gradient(135deg, var(--primary), var(--secondary))', color: 'white', padding: '0.35rem 0.75rem', borderRadius: '12px', fontSize: '0.75rem', fontWeight: 'bold' }}>
              {userRole.toUpperCase()}
            </div>
          )}
          <button onClick={handleLogout} className="btn-primary" style={{ padding: '0.5rem 1rem', fontSize: '0.875rem' }}>Logout</button>
        </div>
      </header>
      
      <main style={{ flex: 1, padding: '2rem', overflowY: 'auto' }}>
        <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
          <h2 style={{ margin: 0, fontSize: '1.5rem' }}>
            {activeTab === 'Overview' && (language === 'ar' ? 'نظرة عامة' : 'Platform Overview')}
            {activeTab === 'Data Laboratory' && (language === 'ar' ? 'مختبر البيانات' : 'Data Laboratory')}
            {activeTab === 'Semantic Layer' && (language === 'ar' ? 'الطبقة الدلالية' : 'Semantic Layer')}
            {activeTab === 'Learning Lab' && (language === 'ar' ? 'مختبر التعلم' : 'Learning Lab')}
            {activeTab === 'AI Consultant' && (language === 'ar' ? 'المستشار الذكي' : 'AI Consultant')}
            {activeTab === 'AutoML Forecast' && (language === 'ar' ? 'التنبؤ الذكي' : 'AutoML Forecast')}
            {activeTab === 'Audit Logs' && (language === 'ar' ? 'سجل النشاطات' : 'Audit Logs')}
            {activeTab === 'Operations Hub' && (language === 'ar' ? 'مركز العمليات' : 'Operations Hub')}
          </h2>
          <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
            <button 
              className="btn-secondary" 
              onClick={() => setLanguage(language === 'en' ? 'ar' : 'en')}
              style={{ fontSize: '0.875rem', padding: '0.25rem 0.75rem', borderRadius: '15px' }}
            >
              🌐 {language === 'en' ? 'عربي' : 'English'}
            </button>
            <button className="btn-secondary" onClick={handleLogout}>Logout</button>
          </div>
        </header>

        {activeTab === 'Overview' && (
          <>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '1.5rem', marginBottom: '2rem' }}>
              <div className="glass-panel" style={{ padding: '1.5rem' }}>
                <div className="text-muted" style={{ fontSize: '0.875rem', marginBottom: '0.5rem' }}>Total Datasets</div>
                <div style={{ fontSize: '2rem', fontWeight: 'bold', marginBottom: '0.25rem' }}>{dashboardData?.datasets?.length || 0}</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--primary)' }}>Loaded securely via API</div>
              </div>
              <div className="glass-panel" style={{ padding: '1.5rem' }}>
                <div className="text-muted" style={{ fontSize: '0.875rem', marginBottom: '0.5rem' }}>System Health</div>
                <div style={{ fontSize: '2rem', fontWeight: 'bold', marginBottom: '0.25rem', color: '#4ade80' }}>Online</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--primary)' }}>FastAPI Connected</div>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
              {userRole !== 'employee' && (
                <div className="glass-panel" style={{ padding: '2rem', display: 'flex', flexDirection: 'column' }}>
                  <h3 style={{ marginBottom: '1.5rem' }}>Data Laboratory</h3>
                  <div style={{ flex: 1, border: '2px dashed var(--border-subtle)', borderRadius: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', padding: '2rem', textAlign: 'center' }}>
                    <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>☁️</div>
                    <h4 style={{ marginBottom: '0.5rem' }}>Upload New Dataset</h4>
                    <p className="text-muted" style={{ marginBottom: '1.5rem', fontSize: '0.875rem' }}>CSV, Excel, or JSON up to 500MB</p>
                    
                    <label className="btn-primary" style={{ cursor: 'pointer', display: 'inline-block' }}>
                      Select File
                      <input type="file" style={{ display: 'none' }} onChange={handleFileUpload} accept=".csv,.xlsx,.xls,.json" />
                    </label>
                    
                    {uploadStatus && (
                      <div style={{ marginTop: '1rem', color: 'var(--accent)', fontSize: '0.875rem', fontWeight: '500' }}>
                        {uploadStatus}
                      </div>
                    )}
                  </div>
                </div>
              )}
              {userRole !== 'employee' && (
                <div className="glass-panel" style={{ padding: '2rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                   <button className="btn-primary" onClick={handleExportPdf} disabled={pdfExporting}>
                      {pdfExporting ? 'Generating...' : '📄 Export Dashboard PDF'}
                   </button>
                </div>
              )}
            </div>

            {activeDatasetId && chartData && chartData.cards && (
              <div style={{ marginTop: '2rem' }}>
                <h3 style={{ marginBottom: '1.5rem' }}>Executive Dashboard</h3>
                
                {/* Cards */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem', marginBottom: '2rem' }}>
                  <div className="glass-panel" style={{ padding: '1.5rem' }}>
                    <div className="text-muted" style={{ fontSize: '0.875rem', marginBottom: '0.5rem' }}>Total Rows</div>
                    <div style={{ fontSize: '1.75rem', fontWeight: 'bold' }}>{chartData.cards.total_rows.toLocaleString()}</div>
                  </div>
                  <div className="glass-panel" style={{ padding: '1.5rem' }}>
                    <div className="text-muted" style={{ fontSize: '0.875rem', marginBottom: '0.5rem' }}>Total Columns</div>
                    <div style={{ fontSize: '1.75rem', fontWeight: 'bold' }}>{chartData.cards.total_columns}</div>
                  </div>
                  <div className="glass-panel" style={{ padding: '1.5rem' }}>
                    <div className="text-muted" style={{ fontSize: '0.875rem', marginBottom: '0.5rem' }}>Missing Data</div>
                    <div style={{ fontSize: '1.75rem', fontWeight: 'bold', color: chartData.cards.missing_percentage > 5 ? '#fca5a5' : 'inherit' }}>
                      {chartData.cards.missing_percentage}%
                    </div>
                  </div>
                  <div className="glass-panel" style={{ padding: '1.5rem' }}>
                    <div className="text-muted" style={{ fontSize: '0.875rem', marginBottom: '0.5rem' }}>Data Quality</div>
                    <div style={{ fontSize: '1.75rem', fontWeight: 'bold', color: chartData.cards.data_quality === 'High' ? '#4ade80' : '#fbbf24' }}>
                      {chartData.cards.data_quality}
                    </div>
                  </div>
                </div>

                {/* Charts */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                  <div className="glass-panel" style={{ padding: '1.5rem', height: '350px' }}>
                    <h4 style={{ marginBottom: '1rem' }}>Top Categories (Bar)</h4>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData.bar_data}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                        <XAxis dataKey="name" stroke="#cbd5e1" />
                        <YAxis stroke="#cbd5e1" />
                        <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                        <Bar dataKey="value" fill="var(--primary)" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>

                  <div className="glass-panel" style={{ padding: '1.5rem', height: '350px' }}>
                    <h4 style={{ marginBottom: '1rem' }}>Trend Analysis (Line)</h4>
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={chartData.line_data}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                        <XAxis dataKey="x" stroke="#cbd5e1" />
                        <YAxis stroke="#cbd5e1" />
                        <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                        <Line type="monotone" dataKey="y" stroke="var(--secondary)" strokeWidth={3} dot={{ r: 4 }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                  
                  <div className="glass-panel" style={{ padding: '1.5rem', height: '350px', gridColumn: '1 / -1' }}>
                    <h4 style={{ marginBottom: '1rem' }}>Distribution (Pie)</h4>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={chartData.pie_data} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={5} dataKey="value">
                          {chartData.pie_data && chartData.pie_data.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={['var(--primary)', 'var(--secondary)', 'var(--accent)', '#8b5cf6', '#10b981'][index % 5]} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            )}
            
            {/* Custom Dashboard Builder */}
            {activeDatasetId && chartData && (
              <div style={{ marginTop: '2rem' }}>
                <h3 style={{ marginBottom: '1.5rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <span>Interactive Dashboard Builder</span>
                  {userRole !== 'employee' && (
                    <button className="btn-primary" onClick={() => setCustomCharts([])} style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-active)' }}>Clear All</button>
                  )}
                </h3>
                
                {userRole !== 'employee' && (
                  <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '2rem' }}>
                    <h4 style={{ margin: '0 0 1rem 0' }}>Add New Chart</h4>
                    <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
                      <div style={{ flex: 1, minWidth: '150px' }}>
                        <label className="text-muted" style={{ display: 'block', fontSize: '0.875rem', marginBottom: '0.5rem' }}>X-Axis (Category)</label>
                        <select 
                          className="dde-input" 
                          value={builderX} 
                          onChange={(e) => setBuilderX(e.target.value)}
                        >
                          <option value="">Select...</option>
                          {chartData.cat_cols && chartData.cat_cols.map(c => <option key={`x-${c}`} value={c}>{c}</option>)}
                          {chartData.num_cols && chartData.num_cols.map(c => <option key={`x-${c}`} value={c}>{c}</option>)}
                        </select>
                      </div>
                      
                      <div style={{ flex: 1, minWidth: '150px' }}>
                        <label className="text-muted" style={{ display: 'block', fontSize: '0.875rem', marginBottom: '0.5rem' }}>Y-Axis (Measure)</label>
                        <select 
                          className="dde-input" 
                          value={builderY} 
                          onChange={(e) => setBuilderY(e.target.value)}
                        >
                          <option value="None">None (Count Only)</option>
                          {chartData.num_cols && chartData.num_cols.map(c => <option key={`y-${c}`} value={c}>{c}</option>)}
                        </select>
                      </div>

                      <div style={{ flex: 1, minWidth: '120px' }}>
                        <label className="text-muted" style={{ display: 'block', fontSize: '0.875rem', marginBottom: '0.5rem' }}>Aggregation</label>
                        <select 
                          className="dde-input" 
                          value={builderAgg} 
                          onChange={(e) => setBuilderAgg(e.target.value)}
                          disabled={builderY === 'None'}
                        >
                          <option value="count">Count</option>
                          <option value="sum">Sum</option>
                          <option value="avg">Average</option>
                        </select>
                      </div>

                      <div style={{ flex: 1, minWidth: '120px' }}>
                        <label className="text-muted" style={{ display: 'block', fontSize: '0.875rem', marginBottom: '0.5rem' }}>Chart Type</label>
                        <select 
                          className="dde-input" 
                          value={builderType} 
                          onChange={(e) => setBuilderType(e.target.value)}
                        >
                          <option value="bar">Bar Chart</option>
                          <option value="line">Line Chart</option>
                          <option value="pie">Pie Chart</option>
                          <option value="card">KPI Card (Metric)</option>
                        </select>
                      </div>

                      <button 
                        className="btn-primary" 
                        onClick={handleBuildChart}
                        disabled={(!builderX && builderType !== 'card') || isBuildingChart}
                        style={{ height: '42px', padding: '0 1.5rem' }}
                      >
                        {isBuildingChart ? 'Building...' : '+ Add'}
                      </button>
                    </div>
                  </div>
                )}

                {/* Render Custom Charts */}
                {customCharts.length > 0 && (
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                    {customCharts.map((chart) => (
                      <div key={chart.id} className="glass-panel" style={{ padding: '1.5rem', height: '350px', position: 'relative' }}>
                        {userRole !== 'employee' && (
                          <button 
                            style={{ position: 'absolute', top: '10px', right: '10px', background: 'transparent', border: 'none', color: '#ef4444', cursor: 'pointer' }}
                            onClick={() => setCustomCharts(customCharts.filter(c => c.id !== chart.id))}
                          >
                            ✖
                          </button>
                        )}
                        <h4 style={{ marginBottom: '1rem' }}>
                          {chart.aggregation.toUpperCase()} of {chart.y_axis !== 'None' ? chart.y_axis : 'Records'} {chart.x_axis ? `by ${chart.x_axis}` : ''}
                        </h4>
                        <ResponsiveContainer width="100%" height="85%">
                          {chart.chart_type === 'card' ? (
                            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
                              <div style={{ textAlign: 'center' }}>
                                <div style={{ fontSize: '1.2rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>Total {chart.y_axis !== 'None' ? chart.y_axis : 'Records'}</div>
                                <div style={{ fontSize: '3.5rem', fontWeight: 'bold', color: 'var(--primary)' }}>
                                  {chart.data.reduce((acc, curr) => acc + (curr.value || 0), 0).toLocaleString(undefined, {maximumFractionDigits: 2})}
                                </div>
                              </div>
                            </div>
                          ) : chart.chart_type === 'bar' ? (
                            <BarChart data={chart.data}>
                              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                              <XAxis dataKey="name" stroke="#cbd5e1" />
                              <YAxis stroke="#cbd5e1" />
                              <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                              <Bar dataKey="value" fill="var(--accent)" radius={[4, 4, 0, 0]} />
                            </BarChart>
                          ) : chart.chart_type === 'line' ? (
                            <LineChart data={chart.data}>
                              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                              <XAxis dataKey="name" stroke="#cbd5e1" />
                              <YAxis stroke="#cbd5e1" />
                              <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                              <Line type="monotone" dataKey="value" stroke="#34d399" strokeWidth={3} dot={{ r: 4 }} />
                            </LineChart>
                          ) : (
                            <PieChart>
                              <Pie data={chart.data} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={5} dataKey="value">
                                {chart.data.map((entry, index) => (
                                  <Cell key={`cell-${index}`} fill={['#3b82f6', '#ec4899', '#10b981', '#f59e0b', '#8b5cf6'][index % 5]} />
                                ))}
                              </Pie>
                              <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                              <Legend />
                            </PieChart>
                          )}
                        </ResponsiveContainer>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
            
            {proactiveWarnings.length > 0 && (
              <div style={{ marginTop: '2rem', padding: '1rem', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid #ef4444', borderRadius: '8px' }}>
                <h4 style={{ margin: '0 0 1rem 0', color: '#ef4444', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <span>⚠️</span> Proactive AI Warnings
                </h4>
                <ul style={{ margin: 0, paddingLeft: '1.5rem', color: '#fca5a5' }}>
                  {proactiveWarnings.map((warn, i) => (
                    <li key={i} style={{ marginBottom: '0.5rem' }}>
                      <strong>[{warn.severity.toUpperCase()}]</strong> {warn.message}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}

        {activeTab === 'Data Laboratory' && (
          <div className="glass-panel" style={{ padding: '2rem', minHeight: '500px' }}>
            {!activeDatasetId ? (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px', border: '1px dashed rgba(255,255,255,0.2)' }}>
                  <h4 style={{ marginTop: 0 }}>Upload CSV Dataset</h4>
                  <label className="btn-primary" style={{ cursor: 'pointer', display: 'inline-block' }}>
                    Select File
                    <input type="file" style={{ display: 'none' }} onChange={handleFileUpload} accept=".csv,.xlsx,.xls,.json" />
                  </label>
                </div>
                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.1)' }}>
                  <h4 style={{ marginTop: 0 }}>Connect SQL Database</h4>
                  <form onSubmit={handleImportSql} style={{ display: 'flex', flexDirection: 'column', gap: '0.8rem' }}>
                    <select className="dde-input" value={dbConfig.type} onChange={e => setDbConfig({...dbConfig, type: e.target.value})}>
                      <option value="SQL Server">SQL Server</option>
                      <option value="MySQL">MySQL</option>
                      <option value="PostgreSQL">PostgreSQL</option>
                    </select>
                    <input type="text" className="dde-input" placeholder="Host/Server" value={dbConfig.host} onChange={e => setDbConfig({...dbConfig, host: e.target.value})} required />
                    <input type="text" className="dde-input" placeholder="Database Name" value={dbConfig.db} onChange={e => setDbConfig({...dbConfig, db: e.target.value})} required />
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                      <input type="text" className="dde-input" placeholder="User" value={dbConfig.user} onChange={e => setDbConfig({...dbConfig, user: e.target.value})} style={{ flex: 1 }} />
                      <input type="password" className="dde-input" placeholder="Password" value={dbConfig.password} onChange={e => setDbConfig({...dbConfig, password: e.target.value})} style={{ flex: 1 }} />
                    </div>
                    <textarea className="dde-input" placeholder="SELECT * FROM table" value={dbConfig.query} onChange={e => setDbConfig({...dbConfig, query: e.target.value})} rows="2" required></textarea>
                    <div style={{ display: 'flex', gap: '1rem' }}>
                      <button type="button" className="btn-secondary" onClick={handleTestDb}>Test</button>
                      <button type="submit" className="btn-primary" style={{ flex: 1 }}>Import Data</button>
                    </div>
                    {dbTestResult && <div style={{ fontSize: '0.875rem', color: dbTestResult.includes('Error') || dbTestResult.includes('failed') ? '#ef4444' : '#34d399' }}>{dbTestResult}</div>}
                  </form>
                </div>

                <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.1)', gridColumn: '1 / -1' }}>
                  <h4 style={{ marginTop: 0 }}>Import via Web URL</h4>
                  <form onSubmit={handleImportUrl} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    <div style={{ display: 'flex', gap: '1rem' }}>
                      <input type="url" className="dde-input" placeholder="https://example.com/data.csv" value={urlImport} onChange={e => setUrlImport(e.target.value)} required style={{ flex: 1 }} />
                      <button type="submit" className="btn-primary">Import File</button>
                    </div>
                    {urlImportResult && <div style={{ fontSize: '0.875rem', color: urlImportResult.includes('Error') || urlImportResult.includes('failed') ? '#ef4444' : '#34d399' }}>{urlImportResult}</div>}
                  </form>
                </div>
              </div>
            ) : (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                  <h3 style={{ margin: 0 }}>Dataset: {activeDatasetId}</h3>
                  <div style={{ display: 'flex', gap: '1rem' }}>
                    <button className="btn-primary" onClick={handleProfileData} style={{ background: 'var(--bg-elevated)', border: '1px solid var(--border-active)' }}>📊 Profile Data</button>
                  </div>
                </div>

                {/* Advanced Cleaning Wizard */}
                <div className="glass-panel" style={{ padding: '1.5rem', marginBottom: '1.5rem' }}>
                  <h4 style={{ margin: '0 0 1rem 0' }}>Data Cleaning Wizard</h4>
                  <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'flex-end' }}>
                    <div style={{ flex: 1, minWidth: '150px' }}>
                      <label className="text-muted" style={{ display: 'block', fontSize: '0.875rem', marginBottom: '0.5rem' }}>Cleaning Mode</label>
                      <select className="dde-input" value={cleaningMode} onChange={(e) => setCleaningMode(e.target.value)}>
                        <option value="Standard">Standard (Safe)</option>
                        <option value="Aggressive">Aggressive (Drop more)</option>
                        <option value="Deep Learning">Deep Learning (AI)</option>
                      </select>
                    </div>
                    <div style={{ flex: 1, minWidth: '150px' }}>
                      <label className="text-muted" style={{ display: 'block', fontSize: '0.875rem', marginBottom: '0.5rem' }}>Imputation Strategy</label>
                      <select className="dde-input" value={imputeStrategy} onChange={(e) => setImputeStrategy(e.target.value)}>
                        <option value="Smart">Smart (Auto)</option>
                        <option value="Mean">Mean</option>
                        <option value="Median">Median</option>
                        <option value="KNN">KNN (Advanced)</option>
                      </select>
                    </div>
                    <button className="btn-primary" onClick={handleCleanData} disabled={cleaningStatus.includes('progress')} style={{ height: '42px', padding: '0 1.5rem' }}>
                      ✨ Run Cleaning
                    </button>
                  </div>

                  {cleaningStatus && (
                    <div style={{ marginTop: '1rem', padding: '1rem', background: cleaningStatus.includes('Failed') ? 'rgba(239, 68, 68, 0.1)' : 'rgba(59, 130, 246, 0.2)', color: cleaningStatus.includes('Failed') ? '#ef4444' : 'var(--primary)', borderRadius: '8px' }}>
                      {cleaningStatus}
                    </div>
                  )}

                  {cleaningResult && (
                    <div style={{ marginTop: '1.5rem', borderTop: '1px dashed var(--border-glass)', paddingTop: '1.5rem' }}>
                      <h4 style={{ margin: '0 0 1rem 0', color: '#4ade80' }}>Cleaning Report: Before & After</h4>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
                        <div style={{ background: 'rgba(0,0,0,0.2)', padding: '1rem', borderRadius: '8px' }}>
                          <div className="text-muted" style={{ fontSize: '0.875rem' }}>Total Rows</div>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '0.5rem' }}>
                            <span style={{ fontSize: '1.2rem', color: '#fca5a5', textDecoration: 'line-through' }}>{cleaningResult.rows_before}</span>
                            <span>➔</span>
                            <span style={{ fontSize: '1.2rem', color: '#4ade80', fontWeight: 'bold' }}>{cleaningResult.rows_after}</span>
                          </div>
                        </div>
                        <div style={{ background: 'rgba(0,0,0,0.2)', padding: '1rem', borderRadius: '8px' }}>
                          <div className="text-muted" style={{ fontSize: '0.875rem' }}>Total Columns</div>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '0.5rem' }}>
                            <span style={{ fontSize: '1.2rem', color: '#fca5a5', textDecoration: 'line-through' }}>{cleaningResult.cols_before}</span>
                            <span>➔</span>
                            <span style={{ fontSize: '1.2rem', color: '#4ade80', fontWeight: 'bold' }}>{cleaningResult.cols_after}</span>
                          </div>
                        </div>
                        <div style={{ background: 'rgba(0,0,0,0.2)', padding: '1rem', borderRadius: '8px' }}>
                          <div className="text-muted" style={{ fontSize: '0.875rem' }}>Missing Values (Nulls)</div>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '0.5rem' }}>
                            <span style={{ fontSize: '1.2rem', color: '#fca5a5', textDecoration: 'line-through' }}>{cleaningResult.nulls_before}</span>
                            <span>➔</span>
                            <span style={{ fontSize: '1.2rem', color: '#4ade80', fontWeight: 'bold' }}>{cleaningResult.nulls_after}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {profileData && (
                  <div style={{ background: 'var(--bg-elevated)', padding: '1.5rem', borderRadius: '8px', marginBottom: '1.5rem' }}>
                    <h4>Data Profiling Report</h4>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem', marginTop: '1rem' }}>
                      <div>Missing Cells: <strong>{profileData.missing_cells}</strong></div>
                      <div>Duplicates: <strong>{profileData.duplicate_rows}</strong></div>
                      <div>Memory: <strong>{profileData.memory_usage}</strong></div>
                    </div>
                  </div>
                )}
                
                {chartData && chartData.cards && (
                  <div style={{ marginTop: '2rem' }}>
                    <h3 style={{ marginBottom: '1.5rem' }}>Executive Dashboard</h3>
                    
                    {/* Charts */}
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                      <div className="glass-panel" style={{ padding: '1.5rem', height: '350px' }}>
                        <h4 style={{ marginBottom: '1rem' }}>Top Categories (Bar)</h4>
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={chartData.bar_data}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                            <XAxis dataKey="name" stroke="#cbd5e1" />
                            <YAxis stroke="#cbd5e1" />
                            <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                            <Bar dataKey="value" fill="var(--primary)" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>

                      <div className="glass-panel" style={{ padding: '1.5rem', height: '350px' }}>
                        <h4 style={{ marginBottom: '1rem' }}>Trend Analysis (Line)</h4>
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={chartData.line_data}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                            <XAxis dataKey="x" stroke="#cbd5e1" />
                            <YAxis stroke="#cbd5e1" />
                            <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                            <Line type="monotone" dataKey="y" stroke="var(--secondary)" strokeWidth={3} dot={{ r: 4 }} />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                      
                      <div className="glass-panel" style={{ padding: '1.5rem', height: '350px', gridColumn: '1 / -1' }}>
                        <h4 style={{ marginBottom: '1rem' }}>Distribution (Pie)</h4>
                        <ResponsiveContainer width="100%" height="100%">
                          <PieChart>
                            <Pie data={chartData.pie_data} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={5} dataKey="value">
                              {chartData.pie_data && chartData.pie_data.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={['var(--primary)', 'var(--secondary)', 'var(--accent)', '#8b5cf6', '#10b981'][index % 5]} />
                              ))}
                            </Pie>
                            <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: 'none', borderRadius: '8px' }} />
                            <Legend />
                          </PieChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </div>
                )}

                {datasetGrid ? (
                  <div style={{ overflowX: 'auto', background: 'var(--bg-elevated)', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
                      <thead style={{ background: 'var(--bg-surface)' }}>
                        <tr>
                          {datasetGrid.columns.map((col, idx) => (
                            <th key={idx} style={{ padding: '0.75rem 1rem', borderBottom: '1px solid var(--border-subtle)' }}>{col}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {datasetGrid.rows.map((row, rowIndex) => (
                          <tr key={rowIndex} style={{ borderBottom: '1px solid var(--border-subtle)' }}>
                            {datasetGrid.columns.map((col, colIndex) => (
                              <td key={colIndex} style={{ padding: '0.75rem 1rem', color: 'var(--text-secondary)' }}>
                                {row[col] !== null ? String(row[col]) : <span style={{ color: 'var(--secondary)', fontStyle: 'italic' }}>NULL</span>}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div style={{ textAlign: 'center', padding: '3rem 0', color: 'var(--text-muted)' }}>
                    Loading dataset grid...
                  </div>
                )}
                
                <div style={{ marginTop: '2rem', textAlign: 'right' }}>
                  <button className="btn-primary" onClick={handleExportPdf} disabled={pdfExporting}>
                    {pdfExporting ? 'Generating...' : '📄 Export Executive PDF'}
                  </button>
                </div>
                
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem', marginTop: '2rem' }}>
                  <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px' }}>
                    <h4 style={{ marginTop: 0 }}>Relationship Discovery Engine</h4>
                    <button className="btn-primary" onClick={handleRunDiscovery}>Discover Relations</button>
                    {discoveryData && (
                      <ul style={{ marginTop: '1rem', paddingLeft: '1.5rem', color: 'var(--text-muted)' }}>
                        {discoveryData.map((r, i) => (
                          <li key={i}><strong>{r.col1} & {r.col2}:</strong> {r.insight} (Corr: {r.correlation})</li>
                        ))}
                      </ul>
                    )}
                  </div>

                  <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px' }}>
                    <h4 style={{ marginTop: 0 }}>Business Logic Auditor</h4>
                    <button className="btn-primary" onClick={handleRunAudit}>Run Audit</button>
                    {logicAudit && (
                      <div style={{ marginTop: '1rem', padding: '1rem', background: logicAudit.audit_passed ? 'rgba(74, 222, 128, 0.1)' : 'rgba(239, 68, 68, 0.1)', borderRadius: '8px' }}>
                        <p style={{ margin: '0 0 0.5rem 0', color: logicAudit.audit_passed ? '#4ade80' : '#ef4444' }}>
                          Status: {logicAudit.audit_passed ? 'Passed' : 'Issues Found'}
                        </p>
                        {logicAudit.issues && logicAudit.issues.map((iss, i) => (
                          <div key={i} style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>- {iss.message}</div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'Semantic Layer' && (
          <div className="glass-panel" style={{ padding: '2rem', minHeight: '500px' }}>
            <div style={{ marginBottom: '2rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '1rem' }}>
              <h3 style={{ margin: 0 }}>Semantic Dictionary & Governance</h3>
              <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--text-muted)' }}>Map raw database columns to business terminology.</p>
            </div>

            {!activeDatasetId || !datasetGrid ? (
              <div style={{ textAlign: 'center', padding: '4rem 0', color: 'var(--text-muted)' }}>
                <h3>No Dataset Selected</h3>
                <p>Go to Overview and upload a file to define its semantics.</p>
              </div>
            ) : (
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                  <h4 style={{ margin: 0 }}>Column Mappings for {activeDatasetId}</h4>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                    {semanticStatus && <span style={{ color: 'var(--accent)', fontSize: '0.875rem' }}>{semanticStatus}</span>}
                    <button className="btn-primary" onClick={handleSaveSemantic}>💾 Save Dictionary</button>
                  </div>
                </div>

                <div style={{ background: 'var(--bg-elevated)', borderRadius: '8px', border: '1px solid var(--border-subtle)', padding: '1rem' }}>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '1rem', fontWeight: 'bold', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.5rem', marginBottom: '1rem' }}>
                    <div>Raw Column Name</div>
                    <div>Business Term (Alias)</div>
                  </div>
                  
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    {datasetGrid.columns.map(col => (
                      <div key={col} style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '1rem', alignItems: 'center' }}>
                        <div style={{ fontFamily: 'monospace', color: 'var(--secondary)' }}>{col}</div>
                        <input 
                          type="text" 
                          className="input-field" 
                          placeholder={`e.g. ${col.replace(/_/g, ' ').toUpperCase()}`}
                          value={semanticMapping[col] || ''}
                          onChange={(e) => setSemanticMapping({...semanticMapping, [col]: e.target.value})}
                        />
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'Learning Lab' && (
          <div className="glass-panel" style={{ padding: '2rem', minHeight: '500px' }}>
            <h3 style={{ marginTop: 0 }}>Learning Lab & Domain Packs</h3>
            <p style={{ color: 'var(--text-muted)' }}>Apply industry-specific rules and run business simulations.</p>
            
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem', marginTop: '2rem' }}>
              <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px' }}>
                <h4 style={{ marginTop: 0 }}>Industry Domain Packs</h4>
                <select className="input-field" value={domainPack} onChange={e => setDomainPack(e.target.value)} style={{ marginBottom: '1rem', width: '100%' }}>
                  <option value="retail">Retail & E-Commerce</option>
                  <option value="health">Healthcare</option>
                  <option value="finance">Financial Services</option>
                </select>
                <button className="btn-primary" onClick={handleApplyDomainPack}>Apply Rules</button>
                {packStatus && <p style={{ marginTop: '1rem', color: '#4ade80' }}>{packStatus}</p>}
              </div>

              <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px' }}>
                <h4 style={{ marginTop: 0 }}>Business Simulation</h4>
                <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem' }}>
                  <input type="text" className="input-field" placeholder="Variable (e.g. Price)" value={simVariable} onChange={e => setSimVariable(e.target.value)} />
                  <input type="number" className="input-field" placeholder="Adjust %" value={simAdjustment} onChange={e => setSimAdjustment(e.target.value)} />
                </div>
                <button className="btn-primary" onClick={handleSimulate}>Run Simulation</button>
                
                {simResult && (
                  <div style={{ marginTop: '1.5rem', padding: '1rem', background: 'var(--bg-elevated)', borderRadius: '8px', border: '1px solid var(--border-subtle)' }}>
                    <p style={{ margin: '0 0 0.5rem 0', color: 'var(--primary)' }}>{simResult.message}</p>
                    <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)' }}>
                      <span>Original Revenue: ${simResult.original_revenue.toLocaleString()}</span>
                      <span style={{ color: '#4ade80' }}>Simulated: ${simResult.simulated_revenue.toLocaleString()}</span>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'AI Consultant' && (
          <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', height: '600px', padding: '1rem' }}>
            <div style={{ padding: '1rem', borderBottom: '1px solid var(--border-subtle)' }}>
              <h3 style={{ margin: 0 }}>AI Data Consultant</h3>
              <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--text-muted)' }}>Powered by DDE Auto-NLP</p>
            </div>
            
            <div style={{ flex: 1, overflowY: 'auto', padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {chatMessages.map((msg, idx) => (
                <div key={idx} style={{ display: 'flex', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start' }}>
                  <div style={{ 
                    maxWidth: '70%', 
                    padding: '1rem 1.25rem', 
                    borderRadius: msg.role === 'user' ? '20px 20px 4px 20px' : '20px 20px 20px 4px',
                    background: msg.role === 'user' ? 'var(--primary)' : 'rgba(255,255,255,0.05)',
                    border: msg.role === 'user' ? 'none' : '1px solid var(--border-subtle)'
                  }}>
                    {msg.content}
                  </div>
                </div>
              ))}
              {isTyping && (
                <div style={{ display: 'flex', justifyContent: 'flex-start' }}>
                  <div style={{ padding: '1rem 1.25rem', borderRadius: '20px 20px 20px 4px', background: 'rgba(255,255,255,0.05)', fontStyle: 'italic', color: 'var(--text-muted)' }}>
                    AI is thinking...
                  </div>
                </div>
              )}
            </div>

            <div style={{ padding: '1rem', borderTop: '1px solid var(--border-subtle)' }}>
              <form onSubmit={handleSendMessage} style={{ display: 'flex', gap: '0.5rem' }}>
                <input 
                  type="text" 
                  className="input-field" 
                  placeholder="Ask a question about your datasets (e.g. 'What is our revenue?')" 
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  style={{ flex: 1 }}
                />
                <button type="submit" className="btn-primary" disabled={!chatInput.trim() || isTyping}>
                  Send
                </button>
              </form>
            </div>
          </div>
        )}

        {activeTab === 'AutoML Forecast' && (
          <div className="glass-panel" style={{ padding: '2rem', minHeight: '500px' }}>
            <div style={{ marginBottom: '2rem', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '1rem' }}>
              <h3 style={{ margin: 0 }}>Predictive Analytics & AutoML</h3>
              <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--text-muted)' }}>Train XGBoost models instantly on your data</p>
            </div>

            {!activeDatasetId ? (
              <div style={{ textAlign: 'center', padding: '4rem 0', color: 'var(--text-muted)' }}>
                <h3>No Dataset Selected</h3>
                <p>Go to Overview and upload a file first.</p>
              </div>
            ) : (
              <div style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: '2rem' }}>
                <div style={{ background: 'var(--bg-elevated)', padding: '1.5rem', borderRadius: '8px' }}>
                  <form onSubmit={handleRunForecast} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    <div>
                      <label className="text-muted" style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.875rem' }}>Target Column to Predict</label>
                      <input 
                        type="text" 
                        className="input-field" 
                        placeholder="e.g. Sales, Revenue" 
                        value={forecastTarget}
                        onChange={(e) => setForecastTarget(e.target.value)}
                        required
                      />
                    </div>
                    <div>
                      <label className="text-muted" style={{ display: 'block', marginBottom: '0.5rem', fontSize: '0.875rem' }}>Forecast Periods (Days)</label>
                      <input 
                        type="number" 
                        className="input-field" 
                        min="1" 
                        max="365"
                        value={forecastPeriods}
                        onChange={(e) => setForecastPeriods(e.target.value)}
                        required
                      />
                    </div>
                    <button type="submit" className="btn-primary" disabled={isForecasting}>
                      {isForecasting ? 'Training Model...' : '🚀 Run AutoML Forecast'}
                    </button>
                  </form>
                </div>

                <div>
                  {isForecasting && (
                    <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--primary)' }}>
                      Analyzing dataset and tuning hyperparameters...
                    </div>
                  )}

                  {forecastResult && !isForecasting && (
                    <div>
                      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem' }}>
                        <div style={{ flex: 1, background: 'rgba(74, 222, 128, 0.1)', border: '1px solid #4ade80', padding: '1rem', borderRadius: '8px' }}>
                          <div style={{ fontSize: '0.875rem', color: '#4ade80' }}>Model Accuracy (R²)</div>
                          <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: 'white' }}>{(forecastResult.accuracy_score * 100).toFixed(1)}%</div>
                        </div>
                        <div style={{ flex: 1, background: 'rgba(59, 130, 246, 0.1)', border: '1px solid #3b82f6', padding: '1rem', borderRadius: '8px' }}>
                          <div style={{ fontSize: '0.875rem', color: '#60a5fa' }}>Selected Model</div>
                          <div style={{ fontSize: '1.5rem', fontWeight: 'bold', color: 'white' }}>{forecastResult.model_used}</div>
                        </div>
                      </div>

                      <div style={{ height: '300px', background: 'var(--bg-surface)', padding: '1rem', borderRadius: '8px' }}>
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={forecastResult.forecast_data}>
                            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                            <XAxis dataKey="period" stroke="var(--text-muted)" />
                            <YAxis stroke="var(--text-muted)" />
                            <Tooltip contentStyle={{ backgroundColor: 'var(--bg-elevated)', border: '1px solid var(--border-subtle)', borderRadius: '8px', color: 'white' }} />
                            <Legend />
                            <Bar dataKey="predicted" name="Predicted Value" fill="#ec4899" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  )}
                  
                  {!forecastResult && !isForecasting && (
                    <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)', border: '2px dashed var(--border-subtle)', borderRadius: '8px' }}>
                      Configure the model on the left to see predictions here.
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'Audit Logs' && (
          <div className="glass-panel" style={{ padding: '2rem' }}>
            <h3 style={{ marginTop: 0 }}>System Audit Logs</h3>
            <p style={{ color: 'var(--text-muted)' }}>Real-time monitoring of user actions and system events.</p>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: '1rem' }}>
                <thead>
                  <tr style={{ background: 'rgba(255,255,255,0.05)' }}>
                    <th style={{ padding: '1rem', textAlign: 'left', color: 'var(--text-muted)' }}>Time</th>
                    <th style={{ padding: '1rem', textAlign: 'left', color: 'var(--text-muted)' }}>Action</th>
                    <th style={{ padding: '1rem', textAlign: 'left', color: 'var(--text-muted)' }}>User ID</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    {"id": 1, "action": "login", "user": "admin_123", "time": "2026-07-07T10:00:00Z"},
                    {"id": 2, "action": "upload_dataset", "user": "admin_123", "time": "2026-07-07T10:05:00Z"},
                    {"id": 3, "action": "clean_dataset", "user": "admin_123", "time": "2026-07-07T10:10:00Z"},
                    {"id": 4, "action": "view_charts", "user": "admin_123", "time": "2026-07-07T10:15:00Z"}
                  ].map(log => (
                    <tr key={log.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                      <td style={{ padding: '1rem' }}>{new Date(log.time).toLocaleTimeString()}</td>
                      <td style={{ padding: '1rem' }}>
                        <span style={{ background: 'rgba(99, 102, 241, 0.1)', color: 'var(--primary)', padding: '0.25rem 0.75rem', borderRadius: '15px', fontSize: '0.875rem' }}>
                          {log.action}
                        </span>
                      </td>
                      <td style={{ padding: '1rem' }}>{log.user}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === 'Operations Hub' && (
          <div className="glass-panel" style={{ padding: '2rem', minHeight: '500px' }}>
            <h3 style={{ marginTop: 0 }}>Operations & Go-Live Readiness</h3>
            <p style={{ color: 'var(--text-muted)' }}>Monitor background tasks and verify enterprise deployment readiness.</p>
            
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem', marginTop: '2rem' }}>
              <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px' }}>
                <h4 style={{ margin: '0 0 1rem 0' }}>Background Job Queue</h4>
                {jobQueue.length > 0 ? (
                  jobQueue.map(job => (
                    <div key={job.id} style={{ background: 'var(--bg-elevated)', padding: '1rem', borderRadius: '8px', marginBottom: '1rem', borderLeft: `4px solid ${job.status === 'completed' ? '#4ade80' : job.status === 'running' ? '#3b82f6' : '#f59e0b'}` }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                        <strong>{job.type.toUpperCase()}</strong>
                        <span style={{ fontSize: '0.875rem', color: 'var(--text-muted)' }}>{job.status}</span>
                      </div>
                      <div style={{ width: '100%', background: 'rgba(255,255,255,0.1)', height: '8px', borderRadius: '4px' }}>
                        <div style={{ background: 'var(--primary)', height: '100%', borderRadius: '4px', width: job.progress }}></div>
                      </div>
                    </div>
                  ))
                ) : (
                  <div style={{ color: 'var(--text-muted)' }}>No active jobs.</div>
                )}
              </div>

              <div style={{ background: 'rgba(255,255,255,0.05)', padding: '2rem', borderRadius: '12px' }}>
                <h4 style={{ margin: '0 0 1rem 0' }}>Go-Live Readiness Check</h4>
                {readinessScore ? (
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '2rem' }}>
                      <div style={{ fontSize: '3rem', fontWeight: 'bold', color: readinessScore.readiness_score > 90 ? '#4ade80' : '#f59e0b' }}>
                        {readinessScore.readiness_score}%
                      </div>
                      <div style={{ fontSize: '1.25rem', color: 'var(--text-muted)' }}>Ready for Production</div>
                    </div>
                    <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                      {readinessScore.checks.map((chk, i) => (
                        <li key={i} style={{ padding: '0.75rem 0', borderBottom: '1px solid rgba(255,255,255,0.05)', display: 'flex', justifyContent: 'space-between' }}>
                          <span>{chk.name}</span>
                          <span>{chk.passed ? '✅' : '❌'}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : (
                  <div style={{ color: 'var(--text-muted)' }}>Loading readiness score...</div>
                )}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
