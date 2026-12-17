import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App'

afterEach(cleanup)

test('shows the welcome message', () => {
    render(<App />)
    expect(screen.getByText('Hello World')).toBeTruthy()
})
