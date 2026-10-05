export const CONTRACTS = {
 CarbonCreditToken: { address: process.env.NEXT_PUBLIC_CARBON_CONTRACT_ADDRESS || "", abi: [] },
 GreenTradeToken: { address: process.env.NEXT_PUBLIC_GREENTRADE_TOKEN_ADDRESS || "", abi: [] }
};
export const NETWORK_CONFIG = { chainId: Number(process.env.NEXT_PUBLIC_CHAIN_ID || 0), name: "configured network", rpcUrl: process.env.NEXT_PUBLIC_BLOCKCHAIN_RPC_URL || "", blockExplorer: null };
export const DEPLOYMENT_INFO = { deployer: null, deploymentTime: null, network: "unavailable" };
export const TEST_ACCOUNTS = [];
