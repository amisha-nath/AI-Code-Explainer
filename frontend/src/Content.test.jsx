import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { Content } from './App.jsx'

describe('structured explanation renderer', () => {
  it('renders only content blocks present in validated data', () => {
    render(<Content result={{ title: 'Simple assignment', blocks: [{ type: 'paragraph', content: 'The value is stored in count.' }] }} />)
    expect(screen.getByRole('heading', { name: 'Simple assignment' })).toBeTruthy()
    expect(screen.getByText('The value is stored in count.')).toBeTruthy()
    expect(document.querySelector('table')).toBeNull()
    expect(document.querySelector('pre')).toBeNull()
  })

  it('renders supported list, code, and table blocks', () => {
    render(<Content result={{ title: 'Walkthrough', blocks: [
      { type: 'numbered_list', items: ['Read the input'] },
      { type: 'code', language: 'python', content: 'x = 1' },
      { type: 'table', headers: ['Step', 'Value'], rows: [['1', '1']] },
    ] }} />)
    expect(screen.getByText('Read the input')).toBeTruthy()
    expect(screen.getByText('x = 1')).toBeTruthy()
    expect(screen.getByRole('columnheader', { name: 'Step' })).toBeTruthy()
  })
})
