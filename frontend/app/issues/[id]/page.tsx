"use client";

import React, { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { api } from '@/services/api';
import { IssueDetailResponse, PredictionResponse, SimilarIssueResponse } from '@/types';
import { Card, CardTitle } from '@/components/shared/Card';
import { Badge } from '@/components/shared/Badge';
import { useIssueRiskSocket } from '@/hooks/useIssueRiskSocket';

export default function IssueDetailsPage() {
  const params = useParams();
  const id = params.id as string;
  
  const [issue, setIssue] = useState<IssueDetailResponse | null>(null);
  const [risk, setRisk] = useState<PredictionResponse | null>(null);
  const [similar, setSimilar] = useState<SimilarIssueResponse[]>([]);
  
  const [loading, setLoading] = useState(true);
  const [riskLoading, setRiskLoading] = useState(true);
  const [highlight, setHighlight] = useState(false);

  const { liveRisk, isConnected } = useIssueRiskSocket(id);
  
  // If liveRisk updates, flash the highlight and update local risk state
  useEffect(() => {
    if (liveRisk) {
      setRisk(liveRisk);
      setHighlight(true);
      const timer = setTimeout(() => setHighlight(false), 2000);
      return () => clearTimeout(timer);
    }
  }, [liveRisk]);

  useEffect(() => {
    async function loadData() {
      if (!id) return;
      try {
        const issueData = await api.getIssueDetails(id);
        setIssue(issueData);
        
        // Fetch these in parallel
        Promise.all([
          api.getIssueRisk(id).then(setRisk),
          api.getSimilarIssues(id).then(setSimilar)
        ]).finally(() => setRiskLoading(false));
        
      } catch (err) {
        console.error("Failed to load issue", err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [id]);

  if (loading) return <div className="p-8 text-gray-500">Loading issue details...</div>;
  if (!issue) return <div className="p-8 text-red-500">Issue not found.</div>;

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <div className="flex items-center space-x-3 mb-2">
            <h1 className="text-3xl font-bold text-gray-900">{issue.external_issue_id}</h1>
            <Badge>{issue.current_status}</Badge>
            <span className="text-sm text-gray-500 bg-gray-100 px-2 py-1 rounded">{issue.priority || 'Unassigned'}</span>
          </div>
          <p className="text-xl text-gray-700">{issue.title}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-8">
        {/* Main Content (Left Col) */}
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardTitle>Description</CardTitle>
            <div className="text-gray-700 whitespace-pre-wrap mt-2">
              {issue.description || "No description provided."}
            </div>
          </Card>

          <Card>
            <CardTitle>Event Timeline</CardTitle>
            <div className="mt-4 space-y-4">
              {issue.events.map((evt) => (
                <div key={evt.id} className="flex space-x-4 border-l-2 border-gray-200 pl-4 pb-4 last:border-0 last:pb-0">
                  <div className="flex-1">
                    <p className="text-sm font-medium text-gray-900">{evt.event_type.replace('_', ' ')}</p>
                    {evt.new_value && (
                      <p className="text-sm text-gray-500 mt-1">
                        Changed from <span className="line-through">{evt.previous_value || 'None'}</span> to <span className="font-semibold">{evt.new_value}</span>
                      </p>
                    )}
                  </div>
                  <div className="text-xs text-gray-400">
                    {new Date(evt.timestamp).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>

        {/* Sidebar (Right Col) */}
        <div className="space-y-6">
          <Card className={`transition-colors duration-500 ${highlight ? 'bg-indigo-100 border-indigo-300' : risk?.risk_level === 'HIGH' ? 'border-red-200 bg-red-50' : risk?.risk_level === 'MEDIUM' ? 'border-yellow-200 bg-yellow-50' : 'border-green-200 bg-green-50'}`}>
            <div className="flex justify-between items-center mb-4">
              <CardTitle>Delay Risk Assessment</CardTitle>
              {isConnected && <span className="flex h-3 w-3"><span className="animate-ping absolute inline-flex h-3 w-3 rounded-full bg-indigo-400 opacity-75"></span><span className="relative inline-flex rounded-full h-3 w-3 bg-indigo-500"></span></span>}
            </div>
            {riskLoading ? (
              <p className="text-sm text-gray-500">Running inference...</p>
            ) : risk ? (
              <div className="mt-4">
                <div className="flex justify-between items-center mb-4">
                  <span className="text-gray-600 text-sm">Risk Score</span>
                  <span className="text-2xl font-bold">{Math.round(risk.risk_score * 100)}%</span>
                </div>
                <div className="mb-4">
                  <Badge variant={risk.risk_level as any}>{risk.risk_level}</Badge>
                </div>
                {risk.predicted_resolution_time && (
                  <p className="text-sm text-gray-700 mb-4">
                    Predicted Resolution: <span className="font-semibold">{risk.predicted_resolution_time.toFixed(1)} days</span>
                  </p>
                )}
                {risk.contributing_factors && Object.keys(risk.contributing_factors).length > 0 && (
                  <div className="mt-4 pt-4 border-t border-black/10">
                    <p className="text-sm font-semibold text-gray-700 mb-2">Key Drivers</p>
                    <ul className="space-y-2 text-sm text-gray-600">
                      {Object.entries(risk.contributing_factors).map(([factor, impact]) => (
                        <li key={factor} className="flex justify-between">
                          <span>{factor.replace(/_/g, ' ')}</span>
                          <span className={impact > 0 ? 'text-red-600' : 'text-green-600'}>
                            {impact > 0 ? '+' : ''}{impact.toFixed(3)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <p className="text-sm text-gray-500">Risk data unavailable.</p>
            )}
          </Card>

          <Card>
            <CardTitle>Similar Issues</CardTitle>
            {riskLoading ? (
              <p className="text-sm text-gray-500">Finding similarities...</p>
            ) : (
              <div className="mt-4 space-y-4">
                {similar.map((sim, i) => (
                  <div key={i} className="bg-gray-50 p-3 rounded-lg text-sm border border-gray-100">
                    <div className="flex justify-between mb-1">
                      <a href={`/issues/${sim.issue_id}`} className="font-semibold text-blue-600 hover:underline">{sim.external_issue_id}</a>
                      <span className="text-gray-500">{Math.round(sim.similarity_score * 100)}% match</span>
                    </div>
                    <p className="text-gray-700 truncate mb-2">{sim.title}</p>
                    <div className="flex justify-between text-xs text-gray-500">
                      <span>Status: {sim.status}</span>
                      {sim.resolution_time_days && <span>Res: {sim.resolution_time_days.toFixed(1)}d</span>}
                    </div>
                  </div>
                ))}
                {similar.length === 0 && <p className="text-sm text-gray-500">No similar issues found.</p>}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
