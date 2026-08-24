"use client";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { BottleneckStat } from '@/types';
import { Card } from '@/components/shared/Card';
import { AlertTriangle } from 'lucide-react';

export default function BottlenecksPage() {
  const [bottlenecks, setBottlenecks] = useState<BottleneckStat[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getBottlenecks()
      .then((data) => {
        // Filter and sort for the worst offenders: High risk and high delay rate
        const filtered = data
          .filter(d => d.risk_level === 'HIGH' || d.delay_rate > 0.2)
          .sort((a, b) => b.delay_rate - a.delay_rate);
        setBottlenecks(filtered);
      })
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-gray-500">Loading bottlenecks...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center space-x-3">
        <AlertTriangle className="w-8 h-8 text-red-600" />
        <h1 className="text-2xl font-bold text-gray-900">Process Bottlenecks</h1>
      </div>
      <p className="text-gray-500 mb-6">Transitions that are severely delaying resolutions and breaching SLAs.</p>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {bottlenecks.map((stat, i) => (
          <Card key={i} className="border-red-100 bg-red-50">
            <div className="flex justify-between items-start mb-4">
              <div>
                <h3 className="text-lg font-bold text-gray-900">
                  {stat.from_status} → {stat.to_status}
                </h3>
                <p className="text-sm text-gray-600 mt-1">{stat.transition_count} total occurrences</p>
              </div>
              <div className="text-right">
                <p className="text-sm font-semibold text-red-600 uppercase tracking-wide">Delay Rate</p>
                <p className="text-2xl font-bold text-red-700">{(stat.delay_rate * 100).toFixed(1)}%</p>
              </div>
            </div>
            
            <div className="grid grid-cols-3 gap-4 pt-4 border-t border-red-200">
              <div>
                <p className="text-xs text-gray-500">Average</p>
                <p className="font-semibold text-gray-800">{stat.average_hours.toFixed(1)}h</p>
              </div>
              <div>
                <p className="text-xs text-gray-500">Median</p>
                <p className="font-semibold text-gray-800">{stat.median_hours.toFixed(1)}h</p>
              </div>
              <div>
                <p className="text-xs text-gray-500">90th Percentile</p>
                <p className="font-semibold text-gray-800">{stat.p90_hours.toFixed(1)}h</p>
              </div>
            </div>
          </Card>
        ))}
        {bottlenecks.length === 0 && (
          <div className="col-span-full p-8 text-center text-green-600 bg-green-50 rounded-xl border border-green-200">
            No critical bottlenecks detected. Process is healthy.
          </div>
        )}
      </div>
    </div>
  );
}
