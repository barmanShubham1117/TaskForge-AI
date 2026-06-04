import { useCallback, useMemo, useReducer, type ReactNode } from 'react'
import { LAST_WORKSPACE_ID_KEY, WorkspaceContext, type WorkspaceContextValue } from './workspaceContextCore'
import type { WorkspaceState } from '../types/WorkspaceState'
import type {
  CheckpointPayload,
  ReasoningGeneratedPayload,
  StageProgressPayload,
  StreamEventEnvelope,
  WorkflowCompletedPayload,
  WorkflowFailedPayload,
  WorkflowStartedPayload,
  WorkspaceStatusPayload,
  WorkspaceUpdatedPayload,
  WorkflowStage,
} from '../types/streaming'
import type { GenerateWorkflowState, WorkflowError, WorkflowStageState } from '../types/workflow'

const stageLabels: Record<WorkflowStage, string> = {
  clarification: 'Analyzing planning context',
  planner: 'Generating sprint plan',
  retrieval: 'Retrieving employee profiles',
  assignment: 'Assigning owners',
  evaluation: 'Evaluating plan quality',
  validation: 'Checking risks',
  assembly: 'Assembling workspace',
  persistence: 'Persisting workspace',
}

const initialStages: WorkflowStageState[] = Object.entries(stageLabels).map(([stage, label]) => ({
  stage: stage as WorkflowStage,
  label,
  status: 'pending',
  progress: 0,
}))

const createInitialWorkflowState = (): GenerateWorkflowState => ({
  status: 'idle',
  workspaceId: null,
  progress: 0,
  activeStage: null,
  stages: initialStages,
  checkpoints: [],
  streamedReasoning: [],
  error: null,
  canRetry: false,
  canCancel: false,
  lastSequence: 0,
  receivedWorkspace: false,
})

interface WorkspaceStoreState {
  workspace: WorkspaceState | null
  workflow: GenerateWorkflowState
}

type WorkspaceAction =
  | { type: 'WORKFLOW_RESET' }
  | { type: 'WORKFLOW_CONNECTING' }
  | { type: 'WORKFLOW_STREAM_OPENED' }
  | { type: 'STREAM_EVENT_RECEIVED'; event: StreamEventEnvelope }
  | { type: 'WORKSPACE_SET'; workspace: WorkspaceState }
  | { type: 'WORKSPACE_CLEAR' }
  | { type: 'WORKFLOW_FAILED'; error: WorkflowError }
  | { type: 'WORKFLOW_CANCELLED' }
  | { type: 'HYDRATION_STARTED' }
  | { type: 'HYDRATION_COMPLETED'; workspace: WorkspaceState }
  | { type: 'HYDRATION_FAILED'; error: WorkflowError }

const initialState: WorkspaceStoreState = {
  workspace: null,
  workflow: createInitialWorkflowState(),
}

const persistWorkspaceId = (workspaceId: string) => {
  localStorage.setItem(LAST_WORKSPACE_ID_KEY, workspaceId)
}

const clearWorkspaceId = () => {
  localStorage.removeItem(LAST_WORKSPACE_ID_KEY)
}

const getWorkspaceIdFromPayload = (payload: unknown): string | null => {
  if (typeof payload === 'object' && payload !== null && 'workspace_id' in payload) {
    const workspaceId = (payload as { workspace_id?: unknown }).workspace_id
    return typeof workspaceId === 'string' ? workspaceId : null
  }

  return null
}

const updateStage = (
  stages: WorkflowStageState[],
  stage: WorkflowStage,
  patch: Partial<WorkflowStageState>,
): WorkflowStageState[] =>
  stages.map((stageState) =>
    stageState.stage === stage ? { ...stageState, ...patch } : stageState,
  )

const markStageCompleted = (
  workflow: GenerateWorkflowState,
  stage: WorkflowStage,
  message?: string,
): GenerateWorkflowState => ({
  ...workflow,
  activeStage: workflow.activeStage === stage ? null : workflow.activeStage,
  stages: updateStage(workflow.stages, stage, {
    status: 'completed',
    completedAt: new Date().toISOString(),
    message,
  }),
})

const handleStreamEvent = (
  state: WorkspaceStoreState,
  event: StreamEventEnvelope,
): WorkspaceStoreState => {
  if (event.sequence <= state.workflow.lastSequence) {
    return state
  }

  if (event.sequence > state.workflow.lastSequence + 1 && import.meta.env.DEV) {
    console.warn('Skipped one or more streaming event sequences.')
  }

  const workflow: GenerateWorkflowState = {
    ...state.workflow,
    lastSequence: event.sequence,
    workspaceId: event.workspace_id ?? state.workflow.workspaceId ?? getWorkspaceIdFromPayload(event.payload),
  }

  if (event.event === 'workflow.started') {
    const payload = event.payload as WorkflowStartedPayload

    return {
      ...state,
      workflow: {
        ...workflow,
        status: 'streaming',
        workspaceId: payload.workspace_id,
        progress: 0,
        canCancel: true,
        canRetry: false,
        error: null,
      },
    }
  }

  if (event.event === 'stage.started') {
    const payload = event.payload as StageProgressPayload

    return {
      ...state,
      workflow: {
        ...workflow,
        status: 'streaming',
        progress: payload.progress,
        activeStage: payload.stage,
        canCancel: true,
        stages: updateStage(workflow.stages, payload.stage, {
          label: payload.label,
          status: 'active',
          progress: payload.progress,
          startedAt: event.timestamp,
          message: undefined,
        }),
      },
    }
  }

  if (event.event === 'stage.completed') {
    const payload = event.payload as StageProgressPayload
    const completedWorkflow = markStageCompleted(
      {
        ...workflow,
        progress: payload.progress,
      },
      payload.stage,
      payload.label,
    )

    return {
      ...state,
      workflow: {
        ...completedWorkflow,
        stages: updateStage(completedWorkflow.stages, payload.stage, {
          label: payload.label,
          progress: payload.progress,
        }),
      },
    }
  }

  if (event.event === 'checkpoint.passed') {
    const payload = event.payload as CheckpointPayload

    return {
      ...state,
      workflow: {
        ...workflow,
        checkpoints: [...workflow.checkpoints, payload],
        stages: updateStage(workflow.stages, payload.stage, {
          code: payload.code,
          message: payload.message,
        }),
      },
    }
  }

  if (event.event === 'checkpoint.failed') {
    const payload = event.payload as CheckpointPayload

    return {
      ...state,
      workflow: {
        ...workflow,
        status: 'failed',
        activeStage: payload.stage,
        checkpoints: [...workflow.checkpoints, payload],
        canCancel: false,
        canRetry: true,
        error: {
          code: payload.code,
          message: payload.message,
          stage: payload.stage,
          recoverable: true,
        },
        stages: updateStage(workflow.stages, payload.stage, {
          status: 'failed',
          code: payload.code,
          message: payload.message,
        }),
      },
    }
  }

  if (event.event === 'reasoning.generated') {
    const payload = event.payload as ReasoningGeneratedPayload

    return {
      ...state,
      workflow: {
        ...workflow,
        streamedReasoning: [...workflow.streamedReasoning, payload.reasoning],
      },
    }
  }

  if (event.event === 'workspace.assembled') {
    const payload = event.payload as WorkspaceStatusPayload

    return {
      ...state,
      workflow: markStageCompleted(
        {
          ...workflow,
          progress: Math.max(workflow.progress, 0.92),
          workspaceId: payload.workspace_id,
        },
        'assembly',
        'Workspace assembled',
      ),
    }
  }

  if (event.event === 'workspace.persisted') {
    const payload = event.payload as WorkspaceStatusPayload

    return {
      ...state,
      workflow: markStageCompleted(
        {
          ...workflow,
          progress: Math.max(workflow.progress, 0.98),
          workspaceId: payload.workspace_id,
        },
        'persistence',
        'Workspace persisted',
      ),
    }
  }

  if (event.event === 'workspace.updated') {
    const payload = event.payload as WorkspaceUpdatedPayload
    persistWorkspaceId(payload.workspace.workspace_id)

    return {
      ...state,
      workspace: payload.workspace,
      workflow: {
        ...workflow,
        workspaceId: payload.workspace.workspace_id,
        receivedWorkspace: true,
        error: null,
      },
    }
  }

  if (event.event === 'workflow.completed') {
    const payload = event.payload as WorkflowCompletedPayload

    return {
      ...state,
      workflow: {
        ...workflow,
        status: 'completed',
        workspaceId: payload.workspace_id,
        progress: 1,
        activeStage: null,
        canCancel: false,
        canRetry: false,
      },
    }
  }

  if (event.event === 'workflow.failed') {
    const payload = event.payload as WorkflowFailedPayload

    return {
      ...state,
      workflow: {
        ...workflow,
        status: 'failed',
        canCancel: false,
        canRetry: true,
        error: {
          code: payload.code ?? 'WORKFLOW_FAILED',
          message: payload.message,
          stage: payload.stage,
          recoverable: true,
        },
      },
    }
  }

  return {
    ...state,
    workflow,
  }
}

const reducer = (state: WorkspaceStoreState, action: WorkspaceAction): WorkspaceStoreState => {
  if (action.type === 'WORKFLOW_RESET') {
    return {
      ...state,
      workflow: createInitialWorkflowState(),
    }
  }

  if (action.type === 'WORKFLOW_CONNECTING') {
    return {
      ...state,
      workflow: {
        ...createInitialWorkflowState(),
        status: 'connecting',
        canCancel: true,
      },
    }
  }

  if (action.type === 'WORKFLOW_STREAM_OPENED') {
    return {
      ...state,
      workflow: {
        ...state.workflow,
        status: 'streaming',
        canCancel: true,
      },
    }
  }

  if (action.type === 'STREAM_EVENT_RECEIVED') {
    return handleStreamEvent(state, action.event)
  }

  if (action.type === 'WORKSPACE_SET' || action.type === 'HYDRATION_COMPLETED') {
    persistWorkspaceId(action.workspace.workspace_id)

    return {
      workspace: action.workspace,
      workflow: {
        ...state.workflow,
        status: action.type === 'HYDRATION_COMPLETED' ? 'completed' : state.workflow.status,
        workspaceId: action.workspace.workspace_id,
        receivedWorkspace: true,
        error: null,
        canRetry: false,
        canCancel: false,
      },
    }
  }

  if (action.type === 'WORKSPACE_CLEAR') {
    clearWorkspaceId()

    return {
      workspace: null,
      workflow: createInitialWorkflowState(),
    }
  }

  if (action.type === 'WORKFLOW_FAILED' || action.type === 'HYDRATION_FAILED') {
    if (action.type === 'HYDRATION_FAILED') {
      clearWorkspaceId()
    }

    return {
      ...state,
      workflow: {
        ...state.workflow,
        status: 'failed',
        error: action.error,
        canCancel: false,
        canRetry: action.error.recoverable,
      },
    }
  }

  if (action.type === 'WORKFLOW_CANCELLED') {
    return {
      ...state,
      workflow: {
        ...state.workflow,
        status: 'cancelled',
        canCancel: false,
        canRetry: true,
        error: {
          code: 'REQUEST_CANCELLED',
          message: 'Generation was cancelled.',
          recoverable: true,
        },
      },
    }
  }

  if (action.type === 'HYDRATION_STARTED') {
    return {
      ...state,
      workflow: {
        ...state.workflow,
        status: 'hydrating',
        canCancel: false,
        canRetry: false,
      },
    }
  }

  return state
}

interface WorkspaceProviderProps {
  children: ReactNode
}

export function WorkspaceProvider({ children }: WorkspaceProviderProps) {
  const [state, dispatch] = useReducer(reducer, initialState)

  const setWorkspace = useCallback((workspace: WorkspaceState | null) => {
    if (workspace) {
      dispatch({ type: 'WORKSPACE_SET', workspace })
      return
    }

    dispatch({ type: 'WORKSPACE_CLEAR' })
  }, [])

  const resetWorkspace = useCallback(() => {
    dispatch({ type: 'WORKSPACE_CLEAR' })
  }, [])

  const applyStreamEvent = useCallback((event: StreamEventEnvelope) => {
    dispatch({ type: 'STREAM_EVENT_RECEIVED', event })
  }, [])

  const value = useMemo<WorkspaceContextValue>(
    () => ({
      workspace: state.workspace,
      workflow: state.workflow,
      setWorkspace,
      resetWorkspace,
      applyStreamEvent,
      setWorkflowConnecting: () => dispatch({ type: 'WORKFLOW_CONNECTING' }),
      setWorkflowStreamOpened: () => dispatch({ type: 'WORKFLOW_STREAM_OPENED' }),
      setWorkflowError: (error) => dispatch({ type: 'WORKFLOW_FAILED', error }),
      setWorkflowCancelled: () => dispatch({ type: 'WORKFLOW_CANCELLED' }),
      setHydrationStarted: () => dispatch({ type: 'HYDRATION_STARTED' }),
      setHydrationFailed: (error) => dispatch({ type: 'HYDRATION_FAILED', error }),
      resetWorkflow: () => dispatch({ type: 'WORKFLOW_RESET' }),
    }),
    [applyStreamEvent, setWorkspace, resetWorkspace, state.workflow, state.workspace],
  )

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>
}
