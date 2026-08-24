"use client";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { DashboardSummary, ResolutionTimeStat } from '@/types';
import { Card, CardTitle } from '@/components/shared/Card';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { Activity, AlertTriangle, CheckCircle2, Clock } from 'lucide-react';

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [resolutionTimes, setResolutionTimes] = useState<ResolutionTimeStat[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [sum, res] = await Promise.all([
          api.getDashboardSummary(),
          api.getResolutionTimes()
        ]);
        setSummary(sum);
        setResolutionTimes(res);
      } catch (err) {
        console.error("Failed to load dashboard data", err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  if (loading) return <div className="p-8 text-gray-500">Loading dashboard...</div>;
  if (!summary) return <div className="p-8 text-red-500">Failed to load dashboard metrics.</div>;

  const kpis = [
    { label: 'Total Issues', value: summary.total_issues, icon: Activity, color: 'text-blue-600', bg: 'bg-blue-50' },
    { label: 'Active Issues', value: summary.active_issues, icon: Clock, color: 'text-orange-600', bg: 'bg-orange-50' },
    { label: 'At-Risk Issues', value: summary.at_risk_issues, icon: AlertTriangle, color: 'text-red-600', bg: 'bg-red-50' },
    { label: 'Delayed Issues', value: summary.delayed_issues, icon: AlertTriangle, color: 'text-red-600', bg: 'bg-red-50' },
    { label: 'Avg Resolution Time', value: `${summary.average_resolution_time_days.toFixed(1)}d`, icon: CheckCircle2, color: 'text-green-600', bg: 'bg-green-50' },
    { label: 'SLA Delay Rate', value: `${(summary.sla_delay_rate * 100).toFixed(1)}%`, icon: AlertTriangle, color: 'text-red-600', bg: 'bg-red-50' }
  ];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Process Overview</h1>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {kpis.map((kpi, i) => {
          const Icon = kpi.icon;
          return (
            <Card key={i} className="flex items-center space-x-4">
              <div className={`p-4 rounded-full ${kpi.bg}`}>
                <Icon className={`w-8 h-8 ${kpi.color}`} />
              </div>
              <div>
                <p className="text-sm font-medium text-gray-500">{kpi.label}</p>
                <p className="text-2xl font-semibold text-gray-900">{kpi.value}</p>
              </div>
            </Card>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-8">
        <Card className="h-96">
          <CardTitle>Resolution Time Distribution (Days)</CardTitle>
          <div className="h-72 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={resolutionTimes}>
                <XAxis dataKey="category" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
