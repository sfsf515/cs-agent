import { http } from './client'
import { USE_MOCK } from './config'
import {
  mockCreateTicket,
  mockListTickets,
  mockTransitionTicket,
} from './mock'
import type {
  Ticket,
  TicketCreate,
  TicketQuery,
  TicketTransition,
} from './types'

export function listTickets(query: TicketQuery = {}): Promise<Ticket[]> {
  if (USE_MOCK) return mockListTickets(query)
  return http<Ticket[]>('/tickets', {
    query: {
      state: query.state && query.state !== 'all' ? query.state : undefined,
      priority: query.priority && query.priority !== 'all' ? query.priority : undefined,
    },
  })
}

export function createTicket(payload: TicketCreate): Promise<Ticket> {
  if (USE_MOCK) return mockCreateTicket(payload)
  return http<Ticket>('/tickets', { method: 'POST', body: payload })
}

export function transitionTicket(payload: TicketTransition): Promise<Ticket> {
  if (USE_MOCK) return mockTransitionTicket(payload)
  return http<Ticket>('/tickets/transition', { method: 'POST', body: payload })
}