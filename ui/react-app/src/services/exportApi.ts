// Interfaces for export API client contracts
export interface PostExportTrelloRequest {
  workspace_id: string
  api_key: string
  token: string
}

export interface PostExportTrelloResponse { export_id: string }
