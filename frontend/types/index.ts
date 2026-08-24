export interface IssueBase {
  title: string;
  description?: string;
  priority?: string;
  issue_type?: string;
  current_status: string;
  assignee?: string;
}

export interface IssueResponse extends IssueBase {
  id: string;
  external_issue_id: string;
  project_id: string;
  created_at: string;
  resolved_at?: string;
}

export interface EventResponse {
  id: string;
  event_type: string;
  previous_value?: string;
  new_value?: string;
  timestamp: string;
  metadata_?: Record<string, any>;
}

export interface IssueDetailResponse extends IssueResponse {
  events: EventResponse[];
}

export interface PredictionResponse {
  risk_score: number;
  risk_level: string;
  predicted_resolution_time?: number;
  contributing_factors?: Record<string, number>;
  model_version_id: string;
  created_at: string;
}

export interface SimilarIssueResponse {
  issue_id: string;
  external_issue_id: string;
  title: string;
  resolution_time_days?: number;
  status: string;
  similarity_score: number;
}

export interface BottleneckStat {
  from_status: string;
  to_status: string;
  average_hours: number;
  median_hours: number;
  p75_hours: number;
  p90_hours: number;
  p95_hours: number;
  transition_count: number;
  delay_rate: number;
  risk_level: string;
}

export interface ResolutionTimeStat {
  category: string;
  value: number;
}

export interface DashboardSummary {
  total_issues: number;
  active_issues: number;
  at_risk_issues: number;
  delayed_issues: number;
  average_resolution_time_days: number;
  sla_delay_rate: number;
}

export interface ModelVersionResponse {
  id: string;
  model_name: string;
  version: string;
  training_date: string;
  dataset_version: string;
  metrics: Record<string, any>;
}
