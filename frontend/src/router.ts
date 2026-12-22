import { createElement } from 'react'
import { createBrowserRouter, type RouteObject } from 'react-router'

import { AdminDashboard } from './pages/admin'
import { Login } from './pages/admin/Login'
import { MirrorDashboard } from './pages/mirror'
import { ADMIN_ENDPOINT, LOGIN_ENDPOINT, MIRROR_ENDPOINT } from './urls'

export const routes: RouteObject[] = [
    { path: '/', Component: AdminDashboard },
    { path: MIRROR_ENDPOINT, Component: MirrorDashboard },
    { path: ADMIN_ENDPOINT, Component: AdminDashboard },
    { path: LOGIN_ENDPOINT, Component: Login },
    { path: '*', element: createElement('main', null, 'Page not found') },
]

export const router = createBrowserRouter(routes)
