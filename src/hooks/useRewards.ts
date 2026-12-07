"use client";

import { useState } from 'react';
import { authenticatedFetch } from '@/lib/mrv';

interface UseRewardsReturn {
  awardPoints: (action: {
    type: 'carbon_offset' | 'calculator_use' | 'water_calculation' | 'plastic_calculation' | 'ai_tool_use' | 'investment' | 'energy_savings';
    amount?: number;
    metadata?: Record<string, any>;
  }) => Promise<{ success: boolean; points_earned?: number; total_points?: number; rank?: number; new_badges?: any[]; error?: string }>;
  loading: boolean;
}

export function useRewards(): UseRewardsReturn {
 const [loading, setLoading] = useState(false);

 const awardPoints: UseRewardsReturn['awardPoints'] = async (action) => {
   setLoading(true);
   try {
     const entityId = typeof action.metadata?.entity_id === 'string'
       ? action.metadata.entity_id
       : crypto.randomUUID();
     const response = await authenticatedFetch('/api/rewards/update', {
       method: 'POST',
       headers: { 'Content-Type': 'application/json' },
       body: JSON.stringify({ type: action.type, amount: action.amount ?? 1, entity_id: entityId }),
     });
     const payload = await response.json();
     const data = payload?.data;
     return {
       success: Boolean(payload?.success),
       points_earned: data?.points_earned,
       total_points: data?.ecoPoints,
       rank: data?.rank,
       new_badges: data?.badges,
     };
   } catch (error) {
     return { success: false, error: error instanceof Error ? error.message : 'Rewards service unavailable.' };
   } finally {
     setLoading(false);
   }
 };

 return { loading, awardPoints };
}
