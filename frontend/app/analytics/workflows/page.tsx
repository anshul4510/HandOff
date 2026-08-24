"use client";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { BottleneckStat } from '@/types';
import { Card } from '@/components/shared/Card';
import { Badge } from '@/components/shared/Badge';

export default function WorkflowAnalyticsPage() {
  const [stats, setStats] = useState<BottleneckStat[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getBottlenecks()
      .then(setStats)
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-gray-500">Loading workflow analytics...</div>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Workflow Transitions</h1>
      <p className="text-gray-500 mb-6">Average time spent in each status before transitioning.</p>

      <Card className="p-0 overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Transition</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Avg Time (hrs)</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Median</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">p90</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Delay Rate</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Risk Level</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {stats.map((stat, i) => (
              <tr key={i} className="hover:bg-gray-50">
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  <span className="font-semibold text-gray-600">{stat.from_status}</span>
                  <span className="mx-2 text-gray-400">→</span>
                  <span className="font-semibold text-gray-900">{stat.to_status}</span>
                  <div className="text-xs text-gray-400 mt-1">Count: {stat.transition_count}</div>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {stat.average_hours.toFixed(1)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {stat.median_hours.toFixed(1)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {stat.p90_hours.toFixed(1)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {(stat.delay_rate * 100).toFixed(1)}%
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm">
                  <Badge variant={stat.risk_level as any}>{stat.risk_level}</Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {stats.length === 0 && <div className="p-8 text-center text-gray-500">No transitions found.</div>}
      </Card>
    </div>
  );
}
