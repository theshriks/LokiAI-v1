import { Workflow, WorkflowStatus, ExecutionLog } from './types';
import { Box, Webhook, Database, Mail, MessageSquare, Clock, Code, Split, ArrowRightCircle, Phone } from 'lucide-react';
import React from 'react';

export const MOCK_WORKFLOWS: Workflow[] = [
  {
    id: 'wf-1',
    name: 'New User Onboarding',
    description: 'Syncs new DB rows to CRM and sends welcome email.',
    status: WorkflowStatus.ACTIVE,
    lastRun: '2 mins ago',
    lastEdited: '2023-10-25T10:30:00Z',
    stats: { success: 1240, failure: 12 },
    tags: ['onboarding', 'crm']
  },
  {
    id: 'wf-2',
    name: 'Weekly Report Generator',
    description: 'Aggregates metrics and posts to Slack.',
    status: WorkflowStatus.INACTIVE,
    lastRun: '5 days ago',
    lastEdited: '2023-10-20T14:15:00Z',
    stats: { success: 45, failure: 0 },
    tags: ['reporting', 'slack']
  },
  {
    id: 'wf-3',
    name: 'Payment Failure Retry',
    description: 'Handles Stripe webhook errors and retries charge.',
    status: WorkflowStatus.ERROR,
    lastRun: '1 hour ago',
    lastEdited: '2023-10-24T09:00:00Z',
    stats: { success: 890, failure: 45 },
    tags: ['finance', 'critical']
  }
];

export const MOCK_EXECUTIONS: ExecutionLog[] = [
  { id: 'ex-1', workflowId: 'wf-1', startTime: '2023-10-25T12:00:00Z', duration: 450, status: 'SUCCESS', trigger: 'Webhook' },
  { id: 'ex-2', workflowId: 'wf-1', startTime: '2023-10-25T11:55:00Z', duration: 1200, status: 'FAILURE', trigger: 'Webhook' },
  { id: 'ex-3', workflowId: 'wf-1', startTime: '2023-10-25T11:50:00Z', duration: 320, status: 'SUCCESS', trigger: 'Manual' },
  { id: 'ex-4', workflowId: 'wf-2', startTime: '2023-10-24T09:00:00Z', duration: 5000, status: 'SUCCESS', trigger: 'Cron' },
];

export const NODE_TYPES_LIST = [
  { type: 'trigger.webhook', label: 'Webhook', icon: <Webhook size={16} />, category: 'Trigger' },
  { type: 'trigger.cron', label: 'Schedule', icon: <Clock size={16} />, category: 'Trigger' },
  { type: 'n.postgres', label: 'Postgres', icon: <Database size={16} />, category: 'Data' },
  { type: 'n.email', label: 'Send Email', icon: <Mail size={16} />, category: 'Communication' },
  { type: 'n.slack', label: 'Slack', icon: <MessageSquare size={16} />, category: 'Communication' },
  { type: 'n.whatsapp', label: 'WhatsApp', icon: <Phone size={16} />, category: 'Communication' },
  { type: 'n.code', label: 'Code', icon: <Code size={16} />, category: 'Logic' },
  { type: 'n.if', label: 'If / Else', icon: <Split size={16} />, category: 'Logic' },
  { type: 'n.http', label: 'HTTP Request', icon: <ArrowRightCircle size={16} />, category: 'Network' },
];