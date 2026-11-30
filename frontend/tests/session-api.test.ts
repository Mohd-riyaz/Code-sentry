import { describe, expect, it } from 'vitest'

import { createHttpServices } from '../src/api/http-services'


describe('session API requests', () => {
    it('sends cookies without a demo authorization token', async () => {
        let requestOptions: RequestInit | undefined

        const fakeFetch: typeof fetch = async (_input, init) => {
            requestOptions = init

            return new Response('[]', {
                status: 200,
                headers: { 'Content-Type': 'application/json' },
            })
        }

        const services = createHttpServices({
            baseUrl: 'http://localhost:8000',
            token: 'demo-token',
            demoUser: 'demo@example.invalid',
            useSession: true,
            fetchImpl: fakeFetch,
        })

        await services.repositories.listRepositories()

        expect(requestOptions?.credentials).toBe('include')

        const headers = requestOptions?.headers as Record<string, string>
        expect(headers.Authorization).toBeUndefined()
        expect(headers['X-Demo-User']).toBeUndefined()
    })
})