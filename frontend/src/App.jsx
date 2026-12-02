import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  ArrowUp, BarChart3, Check, Copy, Download, LoaderCircle, Menu, MessageSquare,
  Mic, Moon, PanelLeftClose, PanelLeftOpen, Paperclip, Pencil, Plus,
  RotateCcw, Search, Square, Sun, ThumbsDown, ThumbsUp, Trash2, X,
} from 'lucide-react';

// In local development Vite proxies /api to the Python server.  In production,
// set VITE_API_URL to the public URL of the deployed Python backend, for example
// https://data-autopilot-api.onrender.com/api.
const API = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '');
const suggestions = [
  'Run a quick health check on this dataset.',
  'Find missing values, duplicates, and risky columns.',
  'Rank the strongest numeric relationships.',
  'Predict FIFA final Brazil vs France using public data.',
];

function apiResourceUrl(url) {
  if (!url || /^https?:\/\//i.test(url) || API === '/api') return url;
  return `${API}${url.replace(/^\/api/, '')}`;
}

function withApiResourceUrls(value) {
  if (Array.isArray(value)) return value.map(withApiResourceUrls);
  if (!value || typeof value !== 'object') return value;
  return Object.fromEntries(Object.entries(value).map(([key, item]) => [
    key,
    key.endsWith('_url') && typeof item === 'string' ? apiResourceUrl(item) : withApiResourceUrls(item),
  ]));
}

async function request(path, options = {}) {
  // Free Render services sleep when idle. Retry transient wake-up errors so a
  // user does not need to resend their upload or question manually.
  const retryDelays = [0, 4000, 8000, 12000];
  let lastFailure;

  for (const delay of retryDelays) {
    if (delay) await new Promise(resolve => setTimeout(resolve, delay));
    try {
      const response = await fetch(`${API}${path}`, options);
      const body = await response.json().catch(() => null);
      if (response.ok && body !== null) return withApiResourceUrls(body);

      const transient = body === null || [502, 503, 504].includes(response.status);
      lastFailure = body?.detail || `Request failed (${response.status})`;
      if (!transient) throw new Error(lastFailure);
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      lastFailure = error.message;
    }
  }

  throw new Error(
    'The analysis server is waking up. Please wait about one minute and try again.'
    + (lastFailure ? ` (${lastFailure})` : '')
  );
}

function Sidebar({ open, sessions, activeId, search, onSearch, onClose, onNew, onSelect, onDelete }) {
  return <aside className={`side ${open ? 'side-open' : ''}`}>
    <div className="side-top"><button className="new" onClick={onNew}><Plus size={18}/>New chat</button><button className="plain side-close" onClick={onClose} aria-label="Hide sidebar"><PanelLeftClose size={19}/></button></div>
    <label className="search"><Search size={16}/><input value={search} onChange={e=>onSearch(e.target.value)} placeholder="Search chats"/></label>
    <div className="side-label">Workspaces</div>
    <div className="chat-list">{sessions.map(item=><div className={`chat-item ${activeId===item.session_id?'current':''}`} key={item.session_id}>
      <button onClick={()=>onSelect(item.session_id)} title={item.title}><MessageSquare size={16}/><span>{item.title}</span></button>
      <button className="trash" onClick={()=>window.confirm('Delete this chat?')&&onDelete(item.session_id)} title="Delete chat"><Trash2 size={15}/></button>
    </div>)}</div>
    <div className="side-brand"><div><BarChart3 size={18}/></div><span><b>Data Autopilot</b><small>Dataset analysis studio</small></span></div>
  </aside>;
}

function DatasetCard({ data, onSuggestion }) {
  const fields = data.profile?.column_names || [];
  return <div className="dataset-card"><div className="dataset-metrics">
    <div><small>Rows</small><b>{data.profile?.rows?.toLocaleString()}</b></div><div><small>Columns</small><b>{data.profile?.columns}</b></div><div><small>Duplicates</small><b>{data.profile?.duplicates?.toLocaleString()}</b></div><div><small>Missing cells</small><b>{Object.values(data.profile?.missing_values||{}).reduce((a,b)=>a+b,0)}</b></div>
  </div>{data.preview?.length>0&&<div className="mini-table"><table><thead><tr>{fields.slice(0,8).map(f=><th key={f}>{f}</th>)}</tr></thead><tbody>{data.preview.slice(0,6).map((row,i)=><tr key={i}>{fields.slice(0,8).map(f=><td key={f}>{String(row[f]??'')}</td>)}</tr>)}</tbody></table></div>}<div className="smart-suggestions"><small>Suggested next steps</small><button onClick={()=>onSuggestion?.('Improve data quality and create a cleaned CSV')}>Improve data quality and create a cleaned CSV<span>→</span></button>{data.suggestions?.map(prompt=><button key={prompt} onClick={()=>onSuggestion?.(prompt)}>{prompt}<span>→</span></button>)}</div>{data.report_url&&<a className="download-result report-download" href={data.report_url} download><Download size={16}/>Download dataset report</a>}</div>;
}

function ModelEvaluator({modelUrl}){
  const file=useRef();
  const [busy,setBusy]=useState(false),[result,setResult]=useState(null),[error,setError]=useState('');
  const evaluate=async selected=>{
    if(!selected)return;
    setBusy(true);setError('');setResult(null);
    try{
      const form=new FormData();form.append('file',selected);
      const response=await fetch(`${modelUrl}/evaluate`,{method:'POST',body:form});
      const body=withApiResourceUrls(await response.json());
      if(!response.ok)throw new Error(body.detail||'Evaluation failed');
      setResult(body);
    }catch(e){setError(e.message)}finally{setBusy(false);if(file.current)file.current.value=''}
  };
  const metrics=result?.metrics||{};
  return <div className="model-evaluator"><input ref={file} hidden type="file" accept=".csv" onChange={e=>evaluate(e.target.files[0])}/><button className="evaluate-button" disabled={busy} onClick={()=>file.current?.click()}>{busy?<LoaderCircle className="spin" size={16}/>:<BarChart3 size={16}/>}Test model with CSV</button>{error&&<div className="evaluation-error">{error}</div>}{result&&<div className="evaluation-result"><b>{result.model_name} test results</b><span>{result.evaluated_rows.toLocaleString()} labeled rows · target: {result.target_column}</span><div>{Object.entries(metrics).map(([key,value])=><small key={key}><b>{key.replaceAll('_',' ').toUpperCase()}</b>{typeof value==='number'?value.toFixed(4):value}</small>)}</div><a className="download-result" href={result.predictions_url} download><Download size={16}/>Download tested predictions CSV</a></div>}</div>;
}

function Message({ message, onRegenerate, onSuggestion }) {
  const [copied,setCopied]=useState(false), [feedback,setFeedback]=useState(null);
  const copy=async()=>{await navigator.clipboard.writeText(message.content);setCopied(true);setTimeout(()=>setCopied(false),1200)};
  if(message.role==='user') return <div className="msg user-msg"><div>{message.content}</div></div>;
  return <div className="msg assistant-msg"><div className="response"><div className="agent"><BarChart3 size={17}/></div><div className="answer"><ReactMarkdown>{message.content||'...'}</ReactMarkdown>{message.datasetPreview&&<DatasetCard data={message.datasetPreview} onSuggestion={onSuggestion}/>} {message.chart_url&&<img className="chart" src={message.chart_url} alt="Generated analysis chart"/>}{message.model_url&&<><a className="download-result" href={message.model_url} download><Download size={16}/>Download trained model pipeline</a>{message.model_url.endsWith('.pkl')&&<ModelEvaluator modelUrl={message.model_url}/>}</>}{message.cleaned_url&&<a className="download-result" href={message.cleaned_url} download><Download size={16}/>Download cleaned CSV</a>}{message.forecast_url&&<a className="download-result" href={message.forecast_url} download><Download size={16}/>Download forecast CSV</a>}{message.source_url&&<a className="download-result" href={message.source_url} download><Download size={16}/>Download sourced historical data</a>}
    {message.content&&<div className="actions"><button onClick={copy} title="Copy response">{copied?<Check size={16}/>:<Copy size={16}/>}</button><button className={feedback==='up'?'picked':''} onClick={()=>setFeedback(feedback==='up'?null:'up')}><ThumbsUp size={16}/></button><button className={feedback==='down'?'picked':''} onClick={()=>setFeedback(feedback==='down'?null:'down')}><ThumbsDown size={16}/></button>{onRegenerate&&<button onClick={onRegenerate} title="Regenerate"><RotateCcw size={16}/></button>}</div>}
  </div></div></div>;
}

function ToolStatus({ steps }) { if(!steps.length)return null; return <div className="tool-status">{steps.map(step=><div key={step.id}><span className={step.state}>{step.state==='complete'?<Check size={12}/>:<LoaderCircle size={12}/>}</span>{step.label}</div>)}</div> }

function Composer({ disabled, generating, uploading, datasetName, onSend, onStop, onUpload }) {
  const [value,setValue]=useState(''),[listening,setListening]=useState(false); const area=useRef(), file=useRef();
  useEffect(()=>{if(area.current){area.current.style.height='0px';area.current.style.height=`${Math.min(area.current.scrollHeight,180)}px`}},[value]);
  const submit=()=>{const text=value.trim();if(!text||disabled||uploading)return;onSend(text);setValue('')};
  const voice=()=>{const R=window.SpeechRecognition||window.webkitSpeechRecognition;if(!R){alert('Voice input is supported in Chrome or Edge.');return}const r=new R();r.lang='en-IN';r.interimResults=true;r.onresult=e=>{let text='';for(let i=e.resultIndex;i<e.results.length;i++)text+=e.results[i][0].transcript;setValue(v=>v?`${v} ${text}`:text)};r.onend=()=>setListening(false);r.onerror=()=>setListening(false);setListening(true);r.start()};
  return <div className="composer-shell"><div className="composer-area">{datasetName&&<div className="attached"><Paperclip size={13}/><span>{datasetName}</span></div>}<div className="composer"><div className="composer-label"><span>Analysis command</span><span>Enter to send, Shift+Enter for new line</span></div><textarea ref={area} value={value} onChange={e=>setValue(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();submit()}}} placeholder={uploading?'Uploading and reading dataset...':'Ask Data Autopilot to analyze, compare, chart, or clean...'} disabled={uploading}/><div className="composer-tools"><div><input ref={file} type="file" accept=".csv,.xlsx,.xls,.json" hidden onChange={e=>{if(e.target.files[0])onUpload(e.target.files[0]);e.target.value=''}}/><button onClick={()=>file.current?.click()} disabled={uploading} title="Attach dataset">{uploading?<LoaderCircle className="spin" size={19}/>:<Paperclip size={19}/>}</button><button onClick={voice} className={listening?'listening':''} title="Voice input"><Mic size={19}/></button></div>{generating?<button className="send" onClick={onStop}><Square size={14} fill="currentColor"/></button>:<button className="send" onClick={submit} disabled={!value.trim()||disabled||uploading}><ArrowUp size={19}/></button>}</div></div></div></div>;
}

export default function App(){
  const [sessions,setSessions]=useState([]),[activeId,setActiveId]=useState(null),[messages,setMessages]=useState([]),[sidebar,setSidebar]=useState(true),[search,setSearch]=useState(''),[generating,setGenerating]=useState(false),[error,setError]=useState(''),[dark,setDark]=useState(true),[dataset,setDataset]=useState(null),[uploading,setUploading]=useState(false),[steps,setSteps]=useState([]),[booting,setBooting]=useState(true); const abort=useRef(),bottom=useRef();
  const refresh=useCallback(async()=>setSessions(await request('/sessions')),[]);
  const open=useCallback(async id=>{const session=await request(`/sessions/${id}`);setActiveId(id);setMessages(session.messages||[]);setError('');setSteps([]);try{setDataset(await request(`/sessions/${id}/dataset`))}catch{setDataset(null)}},[]);
  const create=useCallback(async()=>{const s=await request('/sessions',{method:'POST'});await refresh();await open(s.session_id)},[open,refresh]);
  useEffect(()=>{setDark(localStorage.getItem('theme')!=='light');request('/sessions').then(async list=>{setSessions(list);list[0]?await open(list[0].session_id):await create()}).catch(e=>setError(e.message)).finally(()=>setBooting(false))},[create,open]);
  useEffect(()=>{document.documentElement.classList.toggle('dark',dark);localStorage.setItem('theme',dark?'dark':'light')},[dark]);
  useEffect(()=>{bottom.current?.scrollIntoView({behavior:generating?'auto':'smooth',block:'end'})},[messages,steps,generating]);
  const send=async text=>{
    if(!activeId||generating)return;
    setError('');
    setSteps([{id:'prepare',label:dataset?'Reading the active dataset':'Understanding your request',state:'running'}]);
    setMessages(m=>[...m,{role:'user',content:text}]);
    setGenerating(true);
    const controller=new AbortController();
    abort.current=controller;
    try{
      setSteps([{id:'prepare',label:dataset?'Dataset loaded':'Request understood',state:'complete'},{id:'analyze',label:'Running the analysis agent',state:'running'}]);
      const result=await request(`/sessions/${activeId}/chat`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text}),signal:controller.signal});
      setSteps([]);
      setMessages(m=>[...m,{role:'assistant',content:'',streaming:true}]);
      const words=(result.response||'').match(/\S+\s*/g)||[];
      let displayed='';
      for(const word of words){
        if(controller.signal.aborted)break;
        displayed+=word;
        setMessages(m=>m.map((message,index)=>index===m.length-1?{...message,content:displayed}:message));
        await new Promise(resolve=>setTimeout(resolve,28));
      }
      setMessages(m=>m.map((message,index)=>index===m.length-1?{
        ...message,
        content:controller.signal.aborted?displayed:(result.response||displayed),
        streaming:false,
        chart_url:result.chart_url,
        model_url:result.model_url,
        cleaned_url:result.cleaned_url,
        forecast_url:result.forecast_url,
        source_url:result.source_url
      }:message));
      await refresh();
    }catch(e){
      if(e.name!=='AbortError'){
        setError(e.message);
        setMessages(m=>[...m,{role:'assistant',content:`I couldn't complete that request: ${e.message}`}]);
      }
    }finally{
      setGenerating(false);setSteps([]);abort.current=null;
    }
  };
  const upload=async file=>{if(!activeId||uploading)return;setUploading(true);setError('');try{const form=new FormData();form.append('file',file);const data=await request(`/sessions/${activeId}/upload`,{method:'POST',body:form});setDataset(data);const u=data.understanding||{};const summary=`## Dataset loaded successfully\n\n**${data.name}** contains **${data.profile.rows.toLocaleString()} rows** and **${data.profile.columns} columns**.\n\n- Problem type: **${u.problem_type||'Needs review'}**\n- Possible target: **${u.target_column||'Not detected'}**\n- Numeric columns: **${u.numeric_columns??0}**\n- Categorical columns: **${u.categorical_columns??0}**\n- Missing cells: **${u.total_missing??0}**\n\nYour profile, statistics, missing-value report, and quality checks are cached. Try **“give me insights”**, **“show data quality”**, or **“train and compare models.”**`;setMessages(m=>[...m,{role:'assistant',content:summary,datasetPreview:data}]);await refresh()}catch(e){setError(e.message);try{setDataset(await request(`/sessions/${activeId}/dataset`))}catch{setDataset(null)}}finally{setUploading(false)}};
  const remove=async id=>{await request(`/sessions/${id}`,{method:'DELETE'});const rest=sessions.filter(s=>s.session_id!==id);setSessions(rest);if(id===activeId)(rest[0]?await open(rest[0].session_id):await create())};
  const rename=async()=>{if(!activeId)return;const current=sessions.find(s=>s.session_id===activeId)?.title||'';const title=prompt('Rename chat',current)?.trim();if(title){await request(`/sessions/${activeId}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({title})});await refresh()}};
  const regenerate=()=>{for(let i=messages.length-1;i>=0;i--)if(messages[i].role==='user'){send(messages[i].content);break}};
  const filtered=useMemo(()=>sessions.filter(s=>s.title.toLowerCase().includes(search.toLowerCase())),[sessions,search]); const activeTitle=sessions.find(s=>s.session_id===activeId)?.title||'New chat';
  return <main className="app"><Sidebar open={sidebar} sessions={filtered} activeId={activeId} search={search} onSearch={setSearch} onClose={()=>setSidebar(false)} onNew={create} onSelect={open} onDelete={remove}/>{sidebar&&<button className="overlay" onClick={()=>setSidebar(false)} aria-label="Close sidebar"/>}<section className="main-panel"><header><div><button className="plain toggle" onClick={()=>setSidebar(!sidebar)}>{sidebar?<PanelLeftClose size={20}/>:<PanelLeftOpen size={20}/>}<Menu className="mobile-menu" size={20}/></button><div className="header-logo"><BarChart3 size={18}/></div><span><b>Data Autopilot</b><small>Conversational analytics workbench</small></span></div><div>{dataset&&<span className="dataset-pill"><Paperclip size={14}/>{dataset.name}</span>}<button className="header-button" onClick={rename} title={`Rename ${activeTitle}`}><Pencil size={18}/></button><button className="header-button" onClick={()=>setDark(!dark)}>{dark?<Sun size={19}/>:<Moon size={19}/>}</button></div></header><div className="conversation">{booting?<div className="center muted">Loading chats...</div>:messages.length===0?<div className="welcome"><div className="welcome-logo"><BarChart3 size={26}/></div><label>Data Autopilot</label><h1>Turn raw files into clear analysis.</h1><p>Upload a dataset, ask a question, and get profiling, checks, charts, and model-ready insights in one workspace.</p><div className="suggestions">{suggestions.map(x=><button key={x} onClick={()=>send(x)}>{x}</button>)}</div></div>:<div className="thread">{messages.map((m,i)=><Message message={m} key={`${m.role}-${i}`} onSuggestion={send} onRegenerate={i===messages.length-1&&!generating?regenerate:undefined}/>)}<div ref={bottom}/></div>}</div>{steps.length>0&&<div className="floating-status"><ToolStatus steps={steps}/></div>}{error&&<div className="error"><span>{error}</span><button onClick={()=>setError('')}><X size={16}/></button></div>}<Composer disabled={!activeId} generating={generating} uploading={uploading} datasetName={dataset?.name} onSend={send} onStop={()=>abort.current?.abort()} onUpload={upload}/></section></main>;
}
