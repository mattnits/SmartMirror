import { cleanup, render, screen } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { afterEach, expect, test, vi } from 'vitest'

import { routes } from './router'

vi.mock('./pages/admin', () => ({
    AdminDashboard: () => <div>Admin dashboard</div>,
}))

vi.mock('./pages/mirror', () => ({
    MirrorDashboard: () => <div>Mirror dashboard</div>,
}))

afterEach(cleanup)

test.each([
    ['/', 'Admin dashboard'],
    ['/mirror', 'Mirror dashboard'],
    ['/admin', 'Admin dashboard'],
])('renders route %s as %s', async (path, expected) => {
    const router = createMemoryRouter(routes, { initialEntries: [path] })

    render(<RouterProvider router={router} />)

    expect(await screen.findByText(expected)).toBeTruthy()
})

test('shows a not-found message for unknown paths', async () => {
    const router = createMemoryRouter(routes, { initialEntries: ['/missing'] })

    render(<RouterProvider router={router} />)

    expect(await screen.findByText('Page not found')).toBeTruthy()
})
