"use client";

import React, { useEffect, useState } from 'react';
import { api } from '@/services/api';
import { ModelVersionResponse } from '@/types';
import { Card, CardTitle } from '@/components/shared/Card';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

export default function ModelAnalyticsPage() {
  const [models, setModels] = useState<ModelVersionResponse[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getModels()
      .then(setModels)
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-gray-500">Loading model analytics...</div>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">Model Analytics</h1>
      <p className="text-gray-500 mb-6">Performance metrics for deployed risk-prediction models.</p>

      {models.map((model) => (
        <Card key={model.id} className="mb-6">
          <div className="flex justify-between items-start mb-6 border-b border-gray-100 pb-4">
            <div>
              <h2 className="text-xl font-bold text-gray-900">{model.model_name} <span className="text-sm font-normal text-gray-500 bg-gray-100 px-2 py-1 rounded ml-2">{model.version}</span></h2>
              <p className="text-sm text-gray-500 mt-1">Dataset: {model.dataset_version}</p>
            </div>
            <div className="text-right text-sm text-gray-500">
              Trained on: {new Date(model.training_date).toLocaleDateString()}
            </div>
          </div>

          <CardTitle>Evaluation Metrics</CardTitle>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            {Object.entries(model.metrics).map(([metric, value]) => (
              <div key={metric} className="bg-blue-50 p-4 rounded-lg border border-blue-100">
                <p className="text-xs font-semibold text-blue-600 uppercase tracking-wide">{metric.replace(/_/g, ' ')}</p>
                <p className="text-2xl font-bold text-blue-900 mt-1">{typeof value === 'number' ? value.toFixed(3) : value}</p>
              </div>
            ))}
          </div>
          
          <CardTitle>Metric Comparison</CardTitle>
          <div className="h-64 mt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={Object.entries(model.metrics).map(([k, v]) => ({ name: k.replace(/_/g, ' '), value: v }))} layout="vertical" margin={{ left: 20 }}>
                <XAxis type="number" domain={[0, 1]} />
                <YAxis dataKey="name" type="category" width={100} />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      ))}
    </div>
  );
}
