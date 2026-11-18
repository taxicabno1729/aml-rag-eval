---
title: ethereum.org — ethereum transactions
source: https://ethereum.org/en/developers/docs/transactions/
retrieved: 2026-11-18
licence: ethereum.org website content (see site terms)
publisher: Ethereum Foundation
---

Transactions | ethereum.org Skip to main content Change page Transactions Copy .md Copy .md Edit page   (opens in a new tab) On this page Transactions are cryptographically signed instructions from accounts. An account will initiate a transaction to update the state of the Ethereum network. The simplest transaction is transferring ETH from one account to another. 
 Prerequisites 
 To help you better understand this page, we recommend you first read Accounts and our introduction to Ethereum . 
 What&#x27;s a transaction? 
 An Ethereum transaction refers to an action initiated by an externally-owned account, in other words an account managed by a human, not a contract. For example, if Bob sends Alice 1 ETH, Bob&#x27;s account must be debited and Alice&#x27;s must be credited. This state-changing action takes place within a transaction. 
 Fig. 1 · Applying a transaction World state (t) Every account&#x27;s balance and nonce. Each valid transaction moves it from one state to the next. Transaction The signed transaction: recipient, value, gas limit, fees and the sender&#x27;s nonce. Sender The externally owned account that sends the transaction. It pays the value and the fee, and its nonce counts its transactions. Recipient The account that receives the value. Validator The validator that included the transaction. It keeps the tip: gas used × priority fee. Burn The base fee, gas used × base fee, is burned: removed from circulation for good. Value Carries the value from the sender to the recipient. World state t: ready to apply Accounts Value Structure Apply transaction 4 steps Apply the transaction to follow how it changes the world state, step by step. Sender balance 0 ETH Recipient balance 0 ETH Burned 0 ETH Tip to validator 0 ETH Sender nonce 0 The world state is a plate with two accounts on it, the sender&#x27;s and the recipient&#x27;s, joined by a pipe for the value, with a validator and a burn mark in front. Step 1: the sender signs a transaction sending the recipient 1 ETH and submits it. Step 2: 1 ETH flows from the sender&#x27;s account to the recipient&#x27;s. Step 3: the 0.0042 ETH fee leaves the sender&#x27;s account on a separate pipe and splits: the 0.00399 ETH base fee is burned, and the 0.00021 ETH tip goes on to the validator. Step 4: the sender&#x27;s nonce goes up by one, and the world state becomes t+1: the sender has 1.0042 ETH less, the recipient has 1 ETH more. Applying a transaction: a signed transaction moves the world state from t to t+1. The sender sends the recipient 1 ETH and pays a fee, which is split between a burn and a tip to the validator. 
 Transactions, which change the state of the EVM, need to be broadcast to the whole network. Any node can broadcast a request for a transaction to be executed on the EVM; after this happens, a validator will execute the transaction and propagate the resulting state change to the rest of the network. 
 Transactions require a fee and must be included in a validated block. To make this overview simpler we&#x27;ll cover gas fees and validation elsewhere. 
 A submitted transaction includes the following information: 
 
 from – the address of the sender, that will be signing the transaction. This will be an externally-owned account as contract accounts cannot send transactions 
 to – the receiving address (if an externally-owned account, the transaction will transfer value. If a contract account, the transaction will execute the contract code) 
 signature – the identifier of the sender. This is generated when the sender&#x27;s private key signs the transaction and confirms the sender has authorized this transaction 
 nonce - a sequentially incrementing counter which indicates the transaction number from the account 
 value – amount of ETH to transfer from sender to recipient (denominated in WEI, where 1ETH equals 1e+18wei) 
 input data – optional field to include arbitrary data 
 gasLimit – the maximum amount of gas units that can be consumed by the transaction. The EVM specifies the units of gas required by each computational step 
 maxPriorityFeePerGas - the maximum price of the consumed gas to be included as a tip to the validator 
 maxFeePerGas - the maximum fee per unit of gas willing to be paid for the transaction (inclusive of baseFeePerGas and maxPriorityFeePerGas ) 
 
 Gas is a reference to the computation required to process the transaction by a validator. Users have to pay a fee for this computation. The gasLimit , and maxPriorityFeePerGas determine the maximum transaction fee paid to the validator. More on Gas . 
 The transaction object will look a little like this: 
 { 
 from : " 0xEA674fdDe714fd979de3EdF0F56AA9716B898ec8 " , 
 to : " 0xac03bb73b6a9e108530aff4df5077c2b3d481e5a " , 
 gasLimit : " 21000 " , 
 maxFeePerGas : " 300 " , 
 maxPriorityFeePerGas : " 10 " , 
 nonce : " 0 " , 
 value : " 10000000000 " 
 } 
 Copy JS Show all ( 9 ) 
 But a transaction object needs to be signed using the sender&#x27;s private key. This proves that the transaction could only have come from the sender and was not sent fraudulently. 
 An Ethereum client like Geth will handle this signing process. 
 Example JSON-RPC call: 
 { 
 " id " : 2 , 
 " jsonrpc " : " 2.0 " , 
 " method " : " account_signTransaction " , 
 " params " : [ 
 { 
 " from " : " 0x1923f626bb8dc025849e00f99c25fe2b2f7fb0db " , 
 " gas " : " 0x55555 " , 
 " maxFeePerGas " : " 0x1234 " , 
 " maxPriorityFeePerGas " : " 0x1234 " , 
 " input " : " 0xabcd " , 
 " nonce " : " 0x0 " , 
 " to " : " 0x07a565b7ed7d7a678680a4c162885bedbb695fe0 " , 
 " value " : " 0x1234 " 
 } 
 ] 
 } 
 Copy JSON Show all ( 17 ) 
 Example response: 
 { 
 " jsonrpc " : " 2.0 " , 
 " id " : 2 , 
 " result " : { 
 " raw " : " 0xf88380018203339407a565b7ed7d7a678680a4c162885bedbb695fe080a44401a6e4000000000000000000000000000000000000000000000000000000000000001226a0223a7c9bcf5531c99be5ea7082183816eb20cfe0bbc322e97cc5c7f71ab8b20ea02aadee6b34b45bb15bc42d9c09de4a6754e7000908da72d48cc7704971491663 " , 
 " tx " : { 
 " nonce " : " 0x0 " , 
 " maxFeePerGas " : " 0x1234 " , 
 " maxPriorityFeePerGas " : " 0x1234 " , 
 " gas " : " 0x55555 " , 
 " to " : " 0x07a565b7ed7d7a678680a4c162885bedbb695fe0 " , 
 " value " : " 0x1234 " , 
 " input " : " 0xabcd " , 
 " v " : " 0x26 " , 
 " r " : " 0x223a7c9bcf5531c99be5ea7082183816eb20cfe0bbc322e97cc5c7f71ab8b20e " , 
 " s " : " 0x2aadee6b34b45bb15bc42d9c09de4a6754e7000908da72d48cc7704971491663 " , 
 " hash " : " 0xeba2df809e7a612a0a0d444ccfa5c839624bdc00dd29e3340d46df3870f8a30e " 
 } 
 } 
 } 
 Copy JSON Show all ( 20 ) 
 
 the raw is the signed transaction in Recursive Length Prefix (RLP) encoded form 
 the tx is the signed transaction in JSON form 
 
 With the signature hash, the transaction can be cryptographically proven that it came from the sender and submitted to the network. 
 The data field 
 The vast majority of transactions access a contract from an externally-owned account.
Most contracts are written in Solidity and interpret their data field in accordance with the . 
 The first four bytes specify which function to call, using the hash of the function&#x27;s name and arguments.
You can sometimes identify the function from the selector using this database   (opens in a new tab) . 
 The rest of the calldata is the arguments, encoded as specified in the ABI specs   (opens in a new tab) . 
 For example, lets look at this transaction   (opens in a new tab) .
Use Click to see More to see the calldata. 
 The function selector is 0xa9059cbb . There are several known functions with this signature   (opens in a new tab) .
In this case the contract source code   (opens in a new tab) has been uploaded to Etherscan, so we know the function is transfer(address,uint256) . 
 The rest of the data is: 
 0000000000000000000000004f6742badb049791cd9a37ea913f2bac38d01279 
 000000000000000000000000000000000000000000000000000000003b0559f4 
 Copy 
 According to the ABI specifications, integer values (such as addresses, which are 20-byte integers) appear in the ABI as 32-byte words, padded with zeros in the front.
So we know that the to address is 4f6742badb049791cd9a37ea913f2bac38d01279   (opens in a new tab) .
The value is 0x3b0559f4 = 990206452. 
 Transaction descriptors 
 Because the data field contains opaque hexadecimal bytes, it can be extremely difficult to verify what action a transaction will actually perform. This &quot;blind signing&quot; vulnerability is addressed by Clear Signing   (opens in a new tab) through the use of transaction descriptors   (opens in a new tab) (defined by ERC-7730). 
 The ERC-7730 specification uses transaction descriptors (often structured as JSON files) to enrich the data found in ABIs and structured messages, like EVM transaction calldata, EIP-712 messages, and EIP-4337 User Operations. Developers use these descriptors to map specific transaction variables directly into formatting templates, ensuring the underlying data remains machine-readable for applications. 
 On the frontend, wallets use this formatting context to translate opaque bytecode into clear, human-readable information. By automatically resolving values like token addresses into recognized tickers, or amounts into decimals, users are presented with a plain-language summary of the transaction&#x27;s exact intent (e.g., &#x27;Swap 1000 USDC for at least 0.25 WETH&#x27;) before they sign 
 Types of transactions 
 On Ethereum there are a few different types of transactions: 
 
 Regular transactions: a transaction from one account to another. 
 Contract deployment transactions: a transaction without a &#x27;to&#x27; address, where the data field is used for the contract code. 
 Execution of a contract: a transaction that interacts with a deployed smart contract. In this case, &#x27;to&#x27; address is the smart contract address. 
 
 On gas 
 As mentioned, transactions cost gas to execute. Simple transfer transactions require 21000 units of Gas. 
 So for Bob to send Alice 1 ETH at a baseFeePerGas of 190 gwei and maxPriorityFeePerGas of 10 gwei, Bob will need to pay the following fee: 
 (190 + 10) * 21000 = 4,200,000 gwei 
 --or-- 
 0.0042 ETH 
 Copy 
 Bob&#x27;s account will be debited -1.0042 ETH (1 ETH for Alice + 0.0042 ETH in gas fees) 
 Alice&#x27;s account will be credited +1.0 ETH 
 The base fee will be burned -0.00399 ETH 
 Validator keeps the tip +0.000210 ETH 
 Fig. 2 · Message call Sender The sender: the externally owned account that sends the transaction, pays for gas and gets unused gas back. Gas supply The gas supply: the gas limit, reserved before the code runs and drained as gas is used. Contract The contract: an account controlled by its EVM code, which uses gas for every operation it runs. Gas returned How much unused gas is returned to the sender. Transaction The signed transaction. It sets the gas limit the call may spend. Message The message call, carried from the sender to the contract. Unused gas Gas the call didn&#x27;t use, flowing back to the sender. World state The state of every account: balances, nonces, code and storage. Ready: choose a scenario and send it Accounts Gas Structure Choose scenario Light call Heavy call Out of gas Send transaction 4 steps Choose a scenario and send the transaction to follow its gas step by step. Gas limit 100,000 Gas used 0 Gas returned 0 A transaction enters the world state. Its sender reserves a gas supply equal to the transaction&#x27;s gas limit. A message carries the call to the contract, whose EVM code runs and uses gas for each operation. When execution finishes, the unused gas, which is the gas limit minus the gas used, is returned to the sender. If execution runs out of gas, all of the gas supply is consumed, the contract&#x27;s state changes are reverted, and nothing is returned. How gas moves in a message call, drawn as a fuel rig: the sender&#x27;s pump fills a tank to the gas limit, the contract&#x27;s engine uses what its code needs, and unused gas flows back through a meter. 
 Any gas not used in a transaction is refunded to the user account. 
 Smart contract interactions 
 Gas is required for any transaction that involves a smart contract. 
 Smart contracts can also contain functions known as view   (opens in a new tab) or pure   (opens in a new tab) functions, which do not alter the state of the contract. As such, calling these functions from an EOA will not require any gas. The underlying RPC call for this scenario is eth_call . 
 Unlike when accessed using eth_call , these view or pure functions are also commonly called internally (i.e., from the contract itself or from another contract) which does cost gas. 
 Transaction lifecycle 
 Once the transaction has been submitted the following happens: 
 
 A transaction hash is cryptographically generated:
 0x97d99bc7729211111a21b12c933c949d4f31684f1d6954ff477d0477538ff017 
 The transaction is then broadcasted to the network and added to a transaction pool consisting of all other pending network transactions. 
 A validator must pick your transaction and include it in a block in order to verify the transaction and consider it &quot;successful&quot;. 
 As time passes the block containing your transaction will be upgraded to &quot;justified&quot; then &quot;finalized&quot;. These upgrades make it much
more certain that your transaction was successful and will never be altered. Once a block is &quot;finalized&quot; it could only ever be changed
by a network level attack that would cost many billions of dollars. 
 
 A visual demo 
 Watch Austin walk you through transactions, gas, and mining. 
 Transactions — ETH.BUILD A demonstration of how Ethereum transactions work using the ETH.BUILD educational tool. Watch with transcript   
 Typed Transaction Envelope 
 Ethereum originally had one format for transactions. Each transaction contained a nonce, gas price, gas limit, to address, value, data, v, r, and s. These fields are RLP-encoded , to look something like this: 
 RLP([nonce, gasPrice, gasLimit, to, value, data, v, r, s]) 
 Ethereum has evolved to support multiple types of transactions to allow for new features such as access lists and EIP-1559   (opens in a new tab) to be implemented without affecting legacy transaction formats. 
 EIP-2718   (opens in a new tab) is what allows for this behavior. Transactions are interpreted as: 
 TransactionType || TransactionPayload 
 Where the fields are defined as: 
 
 TransactionType - a number between 0 and 0x7f, for a total of 128 possible transaction types. 
 TransactionPayload - an arbitrary byte array defined by the transaction type. 
 
 Based on the TransactionType value, a transaction can be classified as: 
 
 
 Type 0 (Legacy) Transactions: The original transaction format used since Ethereum&#x27;s launch. They do not include features from EIP-1559   (opens in a new tab) such as dynamic gas fee calculations or access lists for smart contracts. Legacy transactions lack a specific prefix indicating their type in their serialized form, starting with the byte 0xf8 when using Recursive Length Prefix (RLP) encoding. The TransactionType value for these transactions is 0x0 . 
 
 
 Type 1 Transactions: Introduced in EIP-2930   (opens in a new tab) as part of Ethereum&#x27;s Berlin Upgrade , these transactions include an accessList parameter. This list specifies addresses and storage keys the transaction expects to access, helping to potentially reduce gas costs for complex transactions involving smart contracts. EIP-1559 fee market changes are not included in Type 1 transactions. Type 1 transactions also include a yParity parameter, which can either be 0x0 or 0x1 , indicating the parity of the y-value of the secp256k1 signature. They are identified by starting with the byte 0x01 , and their TransactionType value is 0x1 . 
 
 
 Type 2 Transactions , commonly referred to as EIP-1559 transactions, are transactions introduced in EIP-1559   (opens in a new tab) , in Ethereum&#x27;s London Upgrade . They have become the standard transaction type on the Ethereum network. These transactions introduce a new fee market mechanism that improves predictability by separating the transaction fee into a base fee and a priority fee. They start with the byte 0x02 and include fields such as maxPriorityFeePerGas and maxFeePerGas . Type 2 transactions are now the default due to their flexibility and efficiency, especially favored during periods of high network congestion for their ability to help users manage transaction fees more predictably. The TransactionType value for these transactions is 0x2 . 
 
 
 Type 3 (Blob) Transactions were introduced in EIP-4844   (opens in a new tab) as part of Ethereum&#x27;s Dencun Upgrade . These transactions are designed to handle &quot;blob&quot; data (Binary Large Objects) more efficiently, particularly benefiting Layer 2 rollups by providing a way to post data to the Ethereum network at a lower cost. Blob transactions include additional fields such as blobVersionedHashes , maxFeePerBlobGas , and blobGasPrice . They start with the byte 0x03 , and their TransactionType value is 0x3 . Blob transactions represent a significant improvement in Ethereum&#x27;s data availability and scaling capabilities. 
 
 
 Type 4 Transactions were introduced in EIP-7702   (opens in a new tab) as part of Ethereum’s Pectra Upgrade . These transactions are designed to be forward-compatible with account abstraction. They allow EOAs to temporarily behave like smart contract accounts without compromising their original functionality. They include an authorization_list parameter, which specifies the smart contract to which the EOA delegates its authority. After the transaction, the EOA’s code field will have the address of the delegated smart contract. 
 
 
 Further reading 
 
 EIP-2718: Typed Transaction Envelope   (opens in a new tab) 
 
 Know of a community resource that helped you? Edit this page and add it! 
 Related topics 
 
 Accounts 
 Ethereum virtual machine (EVM) 
 Gas 
 
 
 Test your Ethereum knowledge Page last update: October 28, 2026 m   (opens in a new tab) p   (opens in a new tab) c   (opens in a new tab) + 20 See contributors Was this article helpful? Yes No
