
require("dotenv").config();
require("@nomicfoundation/hardhat-toolbox");

module.exports = {
    solidity: {
        version: "0.8.28",
        settings: {
            evmVersion: "cancun",
            modelChecker: {
                engine: "chc",
                targets: [
                    "assert",
                    "underflow",
                    "overflow",
                    "divByZero",
                    "outOfBounds"
                ],
                timeout: 20000,
                showProvedSafe: true,
                showUnproved: true
            }
        }
    },

    networks: {
        hardhat: {},
        localhost: {
            url: "http://127.0.0.1:8545"
        },
        sepolia: {
            url: process.env.SEPOLIA_RPC_URL || "",
            chainId: 11155111,
            accounts: process.env.DEPLOYER_PRIVATE_KEY
                ? [process.env.DEPLOYER_PRIVATE_KEY]
                : []
        }
    }
};
