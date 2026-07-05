export type EntityKind = 'task' | 'approval' | 'followup' | 'panel' | 'log'

export type UnifiedItem = {
  id: string
  kind: EntityKind
  title: string
  status: string
  updatedAt: string
  relatedTaskId?: string
  tags: string[]
  preview: string
}

export type TimelineEvent = {
  id: string
  at: string
  kind: EntityKind | 'system'
  label: string
  severity: 'info' | 'warning' | 'critical'
  entityId?: string
  entityKind?: EntityKind | 'log'
}

export type RuntimeEntry = {
  id: string
  label: string
  format: string
  scope?: string
  role: string
  location: string
  count: number
  status: string
}

export type RuntimeContract = {
  id: string
  label: string
  status: string
  description: string
}

export type RuntimeArchitecture = {
  doctor: {
    ok: boolean
    records: number
    issues: number
    legacyDbFiles: number
  }
  browserContract: RuntimeContract[]
  sourceOfTruth: RuntimeEntry[]
  serviceFiles: RuntimeEntry[]
}

export type DashboardSnapshot = {
  generatedAt: string
  summary: {
    activeTasks: number
    pendingApprovals: number
    dueFollowups: number
    decisionRequests: number
    recentEvents: number
    panels: number
    logs: number
  }
  priorities: UnifiedItem[]
  timeline: TimelineEvent[]
  runtime: RuntimeArchitecture
  health: {
    mode: 'read_only'
    realtime: 'connected' | 'degraded' | 'polling'
    source: 'local_markdown'
    workspace: 'connected' | 'missing'
  }
}

export type EntityDetail = {
  id: string
  kind: EntityKind
  title: string
  status: string
  relatedTaskId?: string
  data: Record<string, unknown>
  rendered?: string
}

export type PaginatedItems = {
  items: UnifiedItem[]
  count: number
}

export type KnowledgeScope = 'public' | 'personal'

export type KnowledgeSource = 'docs' | 'memory' | 'workspace'

export type KnowledgeKind = 'markdown' | 'note' | 'panel'

export type KnowledgeItem = {
  id: string
  title: string
  scope: KnowledgeScope
  source: KnowledgeSource
  kind: KnowledgeKind
  path: string
  updatedAt: string
  tags: string[]
  preview: string
}

export type KnowledgeHealth = {
  publicAvailable: boolean
  personalAvailable: boolean
  counts: {
    public: number
    personal: number
    memory: number
    workspace: number
    total: number
  }
}

export type KnowledgeSnapshot = {
  mainDocs: KnowledgeItem[]
  personalContext: KnowledgeItem[]
  recentWorkspaceFiles: KnowledgeItem[]
  health: KnowledgeHealth
}

export type KnowledgeContent = KnowledgeItem & {
  content: string
}

export type WorkspaceApp = {
  id: string
  title: string
  path: string
  url: string
  updatedAt: string
  scope: 'personal'
  source: 'workspace'
  kind: 'app'
}

export type WorkspaceAppsResponse = {
  items: WorkspaceApp[]
  count: number
}
