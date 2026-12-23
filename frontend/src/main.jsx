import React from 'react'
import { createRoot } from 'react-dom/client'
import * as monaco from 'monaco-editor/esm/vs/editor/editor.api'
import EditorWorker from 'monaco-editor/esm/vs/editor/editor.worker?worker'
import 'monaco-editor/esm/vs/basic-languages/python/python.contribution'
import { loader } from '@monaco-editor/react'
import App from './App.jsx'
import './styles.css'

window.MonacoEnvironment = { getWorker: () => new EditorWorker() }
loader.config({ monaco })

createRoot(document.getElementById('root')).render(<React.StrictMode><App /></React.StrictMode>)
