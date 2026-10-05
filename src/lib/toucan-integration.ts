import { JsonRpcProvider, Signer } from 'ethers';
interface ToucanProject {
  id: string;
  name: string;
  description: string;
  vintage: number;
  methodology: string;
  region: string;
  standard: string;
  verraId?: string;
  totalSupply: string;
  available: string;
  pricePerToken: string;
  imageUrl?: string;
}

interface ToucanRetirement {
  id: string;
  amount: string;
  timestamp: number;
  beneficiary: string;
  retirementMessage: string;
  certificate?: string;
}

export class ToucanIntegrationService {
 async initialize(provider: JsonRpcProvider, signer: Signer) { return false; }
 async getAvailableProjects(): Promise<ToucanProject[]> { throw new Error('Toucan provider unavailable.'); }
 async redeemToTCO2(amount: string, poolToken = 'NCT'): Promise<string | null> { throw new Error('Toucan redemption unavailable.'); }
 async retireCredits(...args: unknown[]): Promise<ToucanRetirement | null> { throw new Error('Toucan retirement unavailable.'); }
 async getRetirementHistory(address: string): Promise<ToucanRetirement[]> { throw new Error('Retirement history unavailable.'); }
 async offsetCarbon(...args: unknown[]): Promise<string | null> { throw new Error('Carbon offset settlement unavailable.'); }
 async getPoolTokenBalance(address: string, poolToken = 'NCT'): Promise<string> { throw new Error('Balance provider unavailable.'); }
 isValidToucanProject(project: unknown): project is ToucanProject { return false; }
}
export const toucanService = new ToucanIntegrationService();
export type { ToucanProject, ToucanRetirement };
