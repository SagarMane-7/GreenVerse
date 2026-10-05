const { ethers } = require('ethers');

/**
 * Read-only local diagnostic. It deliberately uses environment configuration
 * only and never prints or imports private keys or guessed contract addresses.
 */
async function checkConnection() {
  const rpcUrl = process.env.BLOCKCHAIN_RPC_URL;
  const chainId = process.env.CHAIN_ID;
  const contractAddress = process.env.CARBON_CONTRACT_ADDRESS;

  if (!rpcUrl || !chainId || !contractAddress) {
    console.log('Blockchain unavailable: set BLOCKCHAIN_RPC_URL, CHAIN_ID and CARBON_CONTRACT_ADDRESS.');
    return;
  }

  if (!ethers.isAddress(contractAddress)) {
    console.log('Blockchain unavailable: CARBON_CONTRACT_ADDRESS is invalid.');
    return;
  }

  try {
    const provider = new ethers.JsonRpcProvider(rpcUrl);
    const network = await provider.getNetwork();
    if (network.chainId.toString() !== String(chainId)) {
      console.log('Blockchain unavailable: configured chain does not match the provider.');
      return;
    }
    const code = await provider.getCode(contractAddress);
    console.log(code !== '0x'
      ? 'Read-only blockchain RPC reachable; contract code found.'
      : 'Blockchain unavailable: no contract code at the configured address.');
  } catch (error) {
    console.log('Blockchain unavailable: provider request failed.');
  }
}

if (require.main === module) {
  checkConnection();
}

module.exports = { checkConnection };
