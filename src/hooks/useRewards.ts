"use client";

interface UseRewardsReturn {
  awardPoints: (action: {
    type: 'carbon_offset' | 'calculator_use' | 'water_calculation' | 'plastic_calculation' | 'ai_tool_use' | 'investment' | 'energy_savings';
    amount?: number;
    metadata?: Record<string, any>;
  }) => Promise<{ success: boolean; points_earned?: number; total_points?: number; rank?: number; new_badges?: any[]; error?: string }>;
  loading: boolean;
}

export function useRewards(): UseRewardsReturn {
 return {
  loading: false,
  awardPoints: async () => ({ success: false, error: 'Rewards unavailable until authenticated actions and the rewards ledger are connected.' })
 };
}
