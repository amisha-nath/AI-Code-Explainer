import { useEffect, useState } from 'react'
import Editor from '@monaco-editor/react'
import { BookOpen, Braces, Check, ChevronLeft, ChevronRight, CircleHelp, Clock3, Code2, Copy, FilePlus2, History, LoaderCircle, Play, RotateCcw, Sparkles, Trash2 } from 'lucide-react'

const API = 'http://127.0.0.1:8000/api'
const starter = `def find_max(nums):\n    if not nums:\n        return None\n\n    largest = nums[0]\n    for number in nums[1:]:\n        if number > largest:\n            largest = number\n    return largest`

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, { headers: { 'Content-Type': 'application/json' }, ...options })
  if (response.status === 204) return null
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(body.detail || `Request failed (${response.status})`)
  return body
}

function markdownFor(result) {
  return `# ${result.title}\n\n${(result.blocks || []).map(block => {
    if (block.type === 'paragraph') return block.content
    if (block.type === 'heading') return `${'#'.repeat(block.level || 2)} ${block.content}`
    if (block.type === 'bullet_list') return block.items.map(item => `- ${item}`).join('\n')
    if (block.type === 'numbered_list') return block.items.map((item, i) => `${i + 1}. ${item}`).join('\n')
    if (block.type === 'code') return `\`\`\`${block.language}\n${block.content}\n\`\`\``
    if (block.type === 'table') return `| ${block.headers.join(' | ')} |\n| ${block.headers.map(() => '---').join(' | ')} |\n${block.rows.map(row => `| ${row.join(' | ')} |`).join('\n')}`
    if (block.type === 'callout') return `> ${block.title ? `${block.title}: ` : ''}${block.content}`
    return ''
  }).filter(Boolean).join('\n\n')}`
}

export function Content({ result }) {
  if (!result) return null
  return <div className="content">
    {result.diagnostic && <div className="diagnostic"><strong>Parser message</strong><span>Line {result.diagnostic.line ?? 'unknown'}{result.diagnostic.column ? `, column ${result.diagnostic.column}` : ''}: {result.diagnostic.message}</span></div>}
    <h1>{result.title}</h1>
    {(result.blocks || []).map((block, index) => {
      if (block.type === 'paragraph') return <p key={index}>{block.content}</p>
      if (block.type === 'heading') { const Tag = `h${block.level || 2}`; return <Tag key={index}>{block.content}</Tag> }
      if (block.type === 'bullet_list') return <ul key={index}>{block.items.map((item, i) => <li key={i}>{item}</li>)}</ul>
      if (block.type === 'numbered_list') return <ol key={index}>{block.items.map((item, i) => <li key={i}>{item}</li>)}</ol>
      if (block.type === 'code') return <pre key={index}><code>{block.content}</code></pre>
      if (block.type === 'table') return <div className="table-scroll" key={index}><table><thead><tr>{block.headers.map((cell, i) => <th key={i}>{cell}</th>)}</tr></thead><tbody>{block.rows.map((row, r) => <tr key={r}>{row.map((cell, c) => <td key={c}>{cell}</td>)}</tr>)}</tbody></table></div>
      if (block.type === 'callout') return <aside className={`callout ${block.tone}`} key={index}>{block.title && <strong>{block.title}</strong>}<span>{block.content}</span></aside>
      return null
    })}
  </div>
}

export default function App() {
  const [screen, setScreen] = useState('editor')
  const [source, setSource] = useState(starter)
  const [record, setRecord] = useState(null)
  const [result, setResult] = useState(null)
  const [complexity, setComplexity] = useState(null)
  const [trace, setTrace] = useState(null)
  const [savedInteractions, setSavedInteractions] = useState([])
  const [traceInput, setTraceInput] = useState('')
  const [step, setStep] = useState(0)
  const [stepMode, setStepMode] = useState(false)
  const [history, setHistory] = useState([])
  const [health, setHealth] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)

  const loadHistory = async () => { try { setHistory(await request('/snippets')) } catch (e) { setError(e.message) } }
  const checkHealth = async () => { try { setHealth(await request('/health')) } catch { setHealth(null) } }
  useEffect(() => { checkHealth(); loadHistory(); const timer = setInterval(checkHealth, 30000); return () => clearInterval(timer) }, [])

  const startNew = () => { setScreen('editor'); setSource(''); setRecord(null); setResult(null); setComplexity(null); setTrace(null); setSavedInteractions([]); setStepMode(false); setError('') }
  const explain = async () => {
    if (!source.trim()) { setError('Enter Python code before requesting an explanation.'); return }
    setBusy(true); setError('')
    try {
      const data = await request('/snippets', { method: 'POST', body: JSON.stringify({ source_code: source }) })
      setRecord({ id: data.snippet_id, explanation_id: data.explanation_id }); setResult(data.result); setComplexity(data.complexity || null); setTrace(null); setSavedInteractions([]); setScreen('explanation'); await loadHistory()
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const openRecord = async id => {
    setBusy(true); setError('')
    try {
      const data = await request(`/snippets/${id}`); setRecord({ id, explanation_id: data.explanation.id }); setSource(data.snippet.source_code)
      setResult(data.explanation.explanation_json); setComplexity(data.explanation.time_complexity ? { time: data.explanation.time_complexity, space: data.explanation.space_complexity } : null)
      setSavedInteractions(data.interactions || []); setTrace(null); setScreen('explanation')
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const openSimpler = async () => {
    if (result?.diagnostic) return
    setBusy(true); setError('')
    try { const data = await request(`/snippets/${record.id}/simpler`, { method: 'POST' }); setResult(data.result); setScreen('simpler') }
    catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const restoreOriginal = async () => { if (!record?.id) return; const data = await request(`/snippets/${record.id}`); setResult(data.explanation.explanation_json); setComplexity(data.explanation.time_complexity ? { time: data.explanation.time_complexity, space: data.explanation.space_complexity } : null); setScreen('explanation') }
  const openTrace = () => { setTrace(null); setTraceInput(''); setStep(0); setStepMode(false); setScreen('trace') }
  const restoreTrace = interaction => { setTrace(interaction.response_json); setTraceInput(interaction.input_json == null ? '' : JSON.stringify(interaction.input_json, null, 2)); setStep(0); setStepMode(false); setScreen('trace') }
  const generateTrace = async () => {
    let dataInput
    if (traceInput.trim()) { try { dataInput = JSON.parse(traceInput) } catch { setError('Enter valid JSON data, such as [3, 1, 8].'); return } }
    setBusy(true); setError('')
    try { const data = await request(`/snippets/${record.id}/traces`, { method: 'POST', body: JSON.stringify({ has_input: !!traceInput.trim(), input_data: dataInput ?? null }) }); setTrace(data.result); setStep(0); setStepMode(false); if (!traceInput.trim() && data.result.input_data !== null) setTraceInput(JSON.stringify(data.result.input_data, null, 2)); setSavedInteractions(items => [...items, { id: data.interaction_id, interaction_type: 'trace', response_json: data.result }]); await loadHistory() }
    catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const deleteOne = async id => { if (!window.confirm('Delete this snippet and all saved explanations and trace attempts?')) return; try { await request(`/snippets/${id}`, { method: 'DELETE' }); setHistory(items => items.filter(item => item.id !== id)); if (record?.id === id) startNew() } catch (e) { setError(e.message) } }
  const deleteAll = async () => { if (!window.confirm('Delete all saved history? This cannot be undone.')) return; try { await request('/history', { method: 'DELETE', body: JSON.stringify({ confirmed: true }) }); setHistory([]); startNew() } catch (e) { setError(e.message) } }
  const copy = async () => { try { await navigator.clipboard.writeText(markdownFor(result)); setCopied(true); setTimeout(() => setCopied(false), 1800) } catch { setError('Could not copy the explanation. Check browser clipboard permissions.') } }

  const valid = health?.ollama && health?.model_ready
  const viewName = screen === 'simpler' ? 'Simpler explanation' : screen === 'trace' ? 'Example trace' : screen === 'history' ? 'Saved snippets' : screen === 'explanation' ? 'Explanation' : 'New explanation'
  return <div className="app-shell">
    <aside className="sidebar">
      <button className="brand" onClick={startNew}><span className="brand-mark"><Braces size={21}/></span><span>code<span className="brand-accent">explain</span><small>LOCAL LEARNING STUDIO</small></span></button>
      <div className="side-label">WORKSPACE</div>
      <button className={`nav-item ${screen === 'editor' ? 'active' : ''}`} onClick={startNew}><FilePlus2 size={17}/> New explanation</button>
      <button className={`nav-item ${screen === 'history' ? 'active' : ''}`} onClick={() => { setScreen('history'); setError(''); loadHistory() }}><History size={17}/> History <span className="count">{history.length}</span></button>
      <div className="side-bottom"><div className="local-card"><span className={`status-dot ${valid ? 'online' : ''}`}/><div><b>{valid ? 'Local model ready' : 'Local model unavailable'}</b><small>{health?.model || 'Checking local Ollama…'}</small></div></div><div className="privacy"><span className="lock">⌑</span> Your code stays on this device</div></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumb">Workspace <span>/</span> <strong>{viewName}</strong></div><div className="top-actions"><div className="offline-tag"><span/> OFFLINE READY</div><button className="icon-btn" title="About local privacy" aria-label="About local privacy"><CircleHelp size={17}/></button></div></header>
      <div className="page">
        {error && <div className="error-banner" role="alert"><span>{error}</span><button onClick={() => setError('')}>Dismiss</button></div>}
        {screen === 'editor' && <>
          <section className="hero"><div className="eyebrow"><Sparkles size={14}/> MAKE CODE MAKE SENSE</div><h1>Understand code,<br/><em>one step at a time.</em></h1><p>Paste a Python snippet and get a clear, structured explanation. Everything runs locally on your device.</p></section>
          <section className="editor-card"><div className="card-top"><div className="card-title"><Code2 size={17}/><b>Python code</b><span className="language-pill">PYTHON</span></div><button className="text-button" onClick={() => setSource('')}><RotateCcw size={14}/> Clear</button></div><div className="editor-wrap"><Editor height="340px" language="python" value={source} onChange={value => setSource(value || '')} theme="vs-dark" options={{ minimap: { enabled: false }, lineNumbers: 'on', glyphMargin: false, folding: false, renderLineHighlight: 'line', automaticLayout: true, autoIndent: 'full', lineDecorationsWidth: 12, tabSize: 4, insertSpaces: true, scrollBeyondLastLine: false, fontSize: 14, fontFamily: 'Cascadia Code, Consolas, monospace', padding: { top: 14, bottom: 14 }, lineNumbersMinChars: 3 }} onMount={editor => editor.updateOptions({ theme: 'explainer-dark' })} beforeMount={monaco => monaco.editor.defineTheme('explainer-dark', { base: 'vs-dark', inherit: true, rules: [], colors: { 'editor.background': '#111923', 'editorGutter.background': '#0c141e', 'editorLineNumber.foreground': '#617287', 'editorLineNumber.activeForeground': '#b9cce0', 'editorGutter.border': '#27394a', 'editor.lineHighlightBackground': '#172431' } })}/></div><div className="editor-foot"><span><span className="tiny-dot"/> Python 3 · AST checked before explanation</span><span>{source.split('\n').length} lines</span></div></section>
          <div className="submit-row"><span className="no-run"><span>✓</span> Your code will never be run</span><button className="primary-btn" disabled={busy} onClick={explain}>{busy ? <LoaderCircle className="spin" size={17}/> : <Sparkles size={16}/>} {busy ? 'Analyzing locally…' : 'Explain code'} <span className="shortcut">↵</span></button></div>
          {!valid && health && <p className="setup-hint">Start Ollama locally and ensure <code>{health.model}</code> is installed to generate explanations. Syntax checks remain local.</p>}
        </>}
        {(screen === 'explanation' || screen === 'simpler') && <>
          <div className="result-toolbar"><button className="back-link" onClick={startNew}><ChevronLeft size={16}/> New snippet</button><div className="toolbar-actions">{screen === 'explanation' && !result?.diagnostic && <>{savedInteractions.some(item => item.interaction_type === 'simpler_explanation') && <button className="secondary-btn" onClick={() => { const saved = savedInteractions.find(item => item.interaction_type === 'simpler_explanation'); setResult(saved.response_json); setScreen('simpler') }}><BookOpen size={15}/> Saved simpler view</button>}{savedInteractions.filter(item => item.interaction_type === 'trace').map((item, index) => <button className="secondary-btn" key={item.id} onClick={() => restoreTrace(item)}><Play size={14}/> Trace {index + 1}</button>)}<button className="secondary-btn" disabled={busy} onClick={openSimpler}><BookOpen size={15}/> {busy ? 'Working…' : 'Simpler terms'}</button></>}<button className="secondary-btn" onClick={copy}>{copied ? <Check size={15}/> : <Copy size={15}/>} {copied ? 'Copied' : 'Copy explanation'}</button></div></div>
          <div className="result-layout"><article className="result-card"><div className="result-kicker"><span className="result-icon">{screen === 'simpler' ? <BookOpen size={17}/> : <Sparkles size={17}/>}</span><div><span>{screen === 'simpler' ? 'SIMPLER EXPLANATION' : result?.diagnostic ? 'SYNTAX DIAGNOSTIC' : 'CODE EXPLANATION'}</span><small>{result?.diagnostic ? 'Parser feedback · source preserved' : 'Structured walkthrough'}</small></div></div><Content result={result}/>
            {!result?.diagnostic && complexity && screen === 'explanation' && <div className="complexity"><div><Clock3 size={16}/><span>Time complexity</span><b>{complexity.time}</b></div><div><Braces size={16}/><span>Auxiliary space</span><b>{complexity.space}</b></div></div>}
          </article><aside className="source-panel"><div className="source-head"><span>SUBMITTED CODE</span><button onClick={() => navigator.clipboard?.writeText(source)} title="Copy source"><Copy size={14}/></button></div><pre>{source}</pre><div className="source-foot"><span>Python</span><span>{source.split('\n').length} lines</span></div></aside></div>
          <div className="result-actions">{result?.diagnostic && <button className="secondary-btn" onClick={() => setScreen('editor')}><Code2 size={15}/> Edit this code</button>}{screen === 'simpler' && <button className="secondary-btn" onClick={restoreOriginal}><ChevronLeft size={16}/> View original explanation</button>}{!result?.diagnostic && <button className="secondary-btn" onClick={openTrace}><Play size={15}/> Try an execution trace</button>}<button className="primary-btn" onClick={startNew}>Explain another snippet <ChevronRight size={16}/></button></div>
        </>}
        {screen === 'trace' && <>
          <div className="result-toolbar"><button className="back-link" onClick={restoreOriginal}><ChevronLeft size={16}/> Original explanation</button><span className="prediction-chip"><span/> PREDICTION · CODE NOT EXECUTED</span></div>
          <div className="trace-title"><div className="eyebrow"><Play size={13}/> WALK THROUGH AN EXAMPLE</div><h1>Predicted execution trace</h1><p>Values and output may be inaccurate. The submitted Python code was not executed.</p></div>
          <div className="trace-input-card"><label htmlFor="trace-input">EXAMPLE INPUT <span>JSON-compatible data</span></label><textarea id="trace-input" value={traceInput} onChange={e => setTraceInput(e.target.value)} placeholder={'Leave blank to let the model suggest input\nOr enter data such as: [3, 1, 8]'} spellCheck="false"/><div className="trace-input-foot"><span>Edit the example data, then request a new prediction.</span><button className="primary-btn" disabled={busy} onClick={generateTrace}>{busy ? <LoaderCircle size={16} className="spin"/> : <Sparkles size={15}/>} {busy ? 'Predicting…' : 'Generate trace'}</button></div></div>
          {trace && <section className="trace-result"><div className="trace-notice"><strong>{trace.trace_kind === 'ai_prediction' ? 'AI-predicted walkthrough — the submitted code was not executed.' : 'AST-assisted prediction — the submitted code was not executed.'}</strong><span>Values and output may be inaccurate. Confidence: {trace.confidence}.</span></div>{trace.status !== 'ready' ? <div className="limited"><h2>More information is needed</h2><p>{trace.limitation_message}</p></div> : <><div className="trace-meta"><h2>Predicted steps</h2><div><span>{trace.steps.length} steps</span><button className="secondary-btn view-toggle" onClick={() => setStepMode(value => !value)}>{stepMode ? 'Show full table' : 'Step-by-step view'}</button></div></div>{stepMode ? <div className="step-detail"><div className="step-detail-top"><span>STEP {trace.steps[step].step_number}</span>{trace.steps[step].line_number != null && <span>LINE {trace.steps[step].line_number}</span>}</div><h3>{trace.steps[step].event}</h3>{trace.steps[step].code_excerpt && <pre><code>{trace.steps[step].code_excerpt}</code></pre>}<p>{trace.steps[step].explanation}</p>{trace.steps[step].variable_changes?.length > 0 && <div className="step-changes">{trace.steps[step].variable_changes.map((change, i) => <div className="change" key={i}><code>{change.name}</code><span>{change.before ?? '∅'} → {change.after}</span></div>)}</div>}</div> : <div className="table-scroll"><table><thead><tr><th>Step</th><th>Line</th><th>Predicted event and variable changes</th><th>Explanation</th></tr></thead><tbody>{trace.steps.map((row, i) => <tr className={i === step ? 'selected-row' : ''} key={`${row.step_number}-${i}`} onClick={() => setStep(i)}><td>{row.step_number}</td><td>{row.line_number ?? '—'}</td><td><b>{row.event}</b>{row.code_excerpt && <code className="excerpt">{row.code_excerpt}</code>}{row.variable_changes?.map((change, j) => <div className="change" key={j}><code>{change.name}</code><span>{change.before ?? '∅'} → {change.after}</span></div>)}</td><td>{row.explanation}</td></tr>)}</tbody></table></div>}<div className="step-nav"><span>Step {step + 1} of {trace.steps.length}</span><div><button className="secondary-btn" disabled={step <= 0} onClick={() => setStep(x => Math.max(0, x - 1))}><ChevronLeft size={15}/> Previous</button><button className="secondary-btn" disabled={step >= trace.steps.length - 1} onClick={() => setStep(x => Math.min(trace.steps.length - 1, x + 1))}>Next <ChevronRight size={15}/></button></div></div>{trace.predicted_output && <div className="predicted-output"><b>Predicted output</b><code>{trace.predicted_output}</code><small>Prediction only · not verified by running Python</small></div>}</>}</section>}
          <div className="result-actions">{savedInteractions.some(item => item.interaction_type === 'simpler_explanation') && <button className="secondary-btn" onClick={() => { const saved = savedInteractions.find(item => item.interaction_type === 'simpler_explanation'); setResult(saved.response_json); setScreen('simpler') }}><BookOpen size={15}/> View simpler explanation</button>}<button className="secondary-btn" onClick={restoreOriginal}>View original explanation</button><button className="primary-btn" onClick={startNew}>Explain another snippet <ChevronRight size={16}/></button></div>
        </>}
        {screen === 'history' && <section className="history-page"><div className="history-header"><div><div className="eyebrow"><History size={14}/> YOUR LOCAL LIBRARY</div><h1>Saved snippets</h1><p>Your explanations and learning views, stored on this device.</p></div>{history.length > 0 && <button className="danger-btn" onClick={deleteAll}><Trash2 size={15}/> Delete all</button>}</div>{history.length === 0 ? <div className="empty-history"><History size={24}/><h2>No saved snippets yet</h2><p>Explanations will appear here automatically.</p><button className="primary-btn" onClick={startNew}>Explain some code <ChevronRight size={15}/></button></div> : <div className="history-list">{history.map(item => <div className="history-item" key={item.id}><button className="history-open" onClick={() => openRecord(item.id)}><div className="history-file"><Code2 size={18}/></div><div className="history-copy"><b>{item.title}</b><code>{item.source_code.split('\n').slice(0, 2).join(' ').slice(0, 90)}</code><small><Clock3 size={12}/> {new Date(item.created_at).toLocaleString()}</small></div><ChevronRight className="history-arrow" size={18}/></button><button className="delete-btn" aria-label={`Delete ${item.title}`} title="Delete snippet" onClick={() => deleteOne(item.id)}><Trash2 size={15}/></button></div>)}</div>}</section>}
      </div>
      <footer className="footer"><span>AI CODE EXPLAINER <span>·</span> LOCAL BY DESIGN</span><span>AI explanations can be incorrect. Always review carefully.</span></footer>
    </main>
  </div>
}
