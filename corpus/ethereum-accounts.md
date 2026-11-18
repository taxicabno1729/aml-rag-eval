---
title: ethereum.org — ethereum accounts
source: https://ethereum.org/en/developers/docs/accounts/
retrieved: 2026-11-18
licence: ethereum.org website content (see site terms)
publisher: Ethereum Foundation
---

Transactions between externally-owned accounts can only be ETH transfers, unless the recipient has delegated to contract code (see codeHash below) 
 Made up of a cryptographic pair of keys: public and private keys that control account activities 
 
 Contract 
 
 Creating a contract has a cost because you&#x27;re using network storage 
 Can only send messages in response to receiving a transaction 
 Transactions from an external account to a contract account can trigger code which can execute many different actions, such as transferring tokens or even creating a new contract 
 Contract accounts don&#x27;t have private keys. Instead, they are controlled by the logic of the smart contract code 
 
 An account examined 
 Ethereum accounts have four fields: 
 
 nonce – A counter that indicates the number of transactions sent from an externally-owned account or, for a contract account, one more than the number of contracts it has created (contract nonces start at 1, per EIP-161   (opens in a new tab) ). Each EIP-7702 authorization that is applied also increments the authorizing account&#x27;s nonce. Only one transaction with a given nonce can be executed for each account, protecting against replay attacks where signed transactions are repeatedly broadcast and re-executed. 
 balance – The number of wei owned by this address. Wei is a denomination of ETH and there are 1e+18 wei per ETH. 
 codeHash – This hash refers to the code of an account on the Ethereum virtual machine (EVM). Contract accounts have code fragments programmed in that can perform different operations. This EVM code gets executed if the account gets a message call. A contract&#x27;s code cannot be changed once it is deployed, unlike the other account fields. All such code fragments are contained in the state database under their corresponding hashes for later retrieval. This hash value is known as a codeHash. For externally owned accounts, the codeHash field is the hash of an empty string, unless the account has delegated to a smart contract with EIP-7702 . The account&#x27;s code is then a delegation indicator ( 0xef0100 followed by the contract&#x27;s address), which the account can change or clear with a new authorization. 
 storageRoot – Sometimes known as a storage hash. A 256-bit hash of the root node of a Merkle Patricia Trie that encodes the storage contents of the account (a mapping between 256-bit integer values), encoded into the trie as a mapping from the Keccak 256-bit hash of the 256-bit integer keys to the RLP-encoded 256-bit integer values. This trie encodes the hash of the storage contents of this account, and is empty by default. 
 
 Fig. 1 · An account examined Address The account&#x27;s identifier: 20 bytes, written as 0x and 40 hexadecimal characters. Account state The account&#x27;s four fields: nonce, balance, storageRoot and codeHash. Account storage The account&#x27;s storage: a mapping between 256-bit integer values, empty by default. EVM code Code that runs when the account gets a message call. A contract&#x27;s code can&#x27;t be changed. An externally owned account has none unless it delegates to a contract (EIP-7702). storageRoot A 256-bit hash of the root node of the Merkle Patricia Trie that encodes the account&#x27;s storage. codeHash The hash of the account&#x27;s EVM code, under which the code is kept in the state database. Account An entity with an ETH balance that can send messages on Ethereum: user-controlled, or a smart contract. Ready: examine the account Accounts Structure Choose scenario Externally owned Contract Examine account 4 steps Choose a scenario and examine the account to follow its address and four fields, step by step. Address – nonce – balance – storageRoot – codeHash – A plate (the account) carries, from left to right, the address, the account state as a stack of four slabs (nonce, balance, storageRoot and codeHash), and the two parts the hash slabs connect to: the account storage, a tank at the back, and the EVM code, a block at the front. Step 1: the address leads into the account state. Step 2: the nonce and the balance, in wei. Step 3: storageRoot, the root hash of the trie that encodes the account&#x27;s storage. Step 4: codeHash, the hash of the account&#x27;s EVM code. In the externally owned account scenario the storage tank is empty and the code block is an empty outline: its storage trie is empty, and its codeHash is the hash of an empty string. An account examined: its address leads to the account state, four fields. The nonce and balance are values; storageRoot and codeHash are hashes of the account&#x27;s storage and its EVM code. 
 Externally-owned accounts and key pairs 
 An account is made up of a pair of cryptographic keys: public and private. They help prove that a transaction was actually signed by the sender and prevent forgeries. Your private key is what you use to sign transactions, so it grants you custody over the funds associated with your account. You never really hold cryptocurrency, you hold private keys – the funds are always on Ethereum&#x27;s ledger. 
 This prevents malicious actors from broadcasting fake transactions because you can always verify the sender of a transaction. 
 If Alice wants to send ether from her own account to Bob’s account, Alice needs to create a transaction request and send it out to the network for verification. Ethereum’s usage of public-key cryptography ensures that Alice can prove that she originally initiated the transaction request. Without cryptographic mechanisms, a malicious adversary Eve could simply publicly broadcast a request that looks something like “send 5 ETH from Alice’s account to Eve’s account,” and no one would be able to verify that it didn’t come from Alice. 
 Account creation 
 When you want to create an account, most libraries will generate you a random private key. 
 A private key is made up of 64 hex characters and can be encrypted with a password. 
 Example: 
 fffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd036415f 
 The public key is generated from the private key using the Elliptic Curve Digital Signature Algorithm   (opens in a new tab) . You get a public address for your account by taking the last 20 bytes of the Keccak-256 hash of the public key and adding 0x to the beginning. 
 This means an Externally owned account (EOA) has a 42-character address (20-byte segment which is 40 hexadecimal characters plus the 0x prefix). 
 Example: 
 0x5e97870f263700f46aa00d967821199b9bc5a120 
 The following example shows how to use a signing tool called Clef   (opens in a new tab) to generate a new account. Clef is an account management and signing tool that comes bundled with the Ethereum client, Geth   (opens in a new tab) . The clef newaccount command creates a new key pair and saves them in an encrypted keystore. 
 > clef newaccount --keystore &#x3C;path> 
 
 Please enter a password for the new account to be created: 
 > &#x3C;password> 
 
 ------------ 
 INFO [10-28|16:19:09.156] Your new key was generated address=0x5e97870f263700f46aa00d967821199b9bc5a120 
 WARN [10-28|16:19:09.306] Please backup your key file path=/home/user/go-ethereum/data/keystore/UTC--2022-10-28T15-19-08.000825927Z--5e97870f263700f46aa00d967821199b9bc5a120 
 WARN [10-28|16:19:09.306] Please remember your password! 
 Generated account 0x5e97870f263700f46aa00d967821199b9bc5a120 
 Copy Show all ( 10 ) 
 Geth documentation   (opens in a new tab) 
 It is possible to derive new public keys from your private key, but you cannot derive a private key from public keys. It is vital to keep your private keys safe and, as the name suggests, PRIVATE . 
 You need a private key to sign messages and transactions which output a signature. Others can then take the signature to derive your public key, proving the author of the message. In your application, you can use a JavaScript library to send transactions to the network. 
 Contract accounts 
 Contract accounts also have a 42 character hexadecimal address: 
 Example: 
 0x06012c8cf97bead5deae237070f9587f8e7a266d 
 The contract address is usually given when a contract is deployed to the Ethereum Blockchain. The address comes from the creator&#x27;s address and the number of transactions sent from that address (the “nonce”). This is how the CREATE operation derives an address. 
 Contracts can also be deployed with CREATE2   (opens in a new tab) , which derives the address from the creator&#x27;s address, a value the creator picks (the “salt”), and a hash of the contract&#x27;s creation code. No nonce is involved, so the address can be calculated before the contract exists and stays the same no matter how many other transactions the creator sends in the meantime. This makes it possible to reference a contract that has not been deployed yet. 
 Validator keys 
 There is also another type of key in Ethereum, introduced when Ethereum switched from proof-of-work to proof-of-stake based consensus. These are &#x27;BLS&#x27; keys and they are used to identify validators. These keys can be efficiently aggregated to reduce the bandwidth required for the network to come to consensus. Without this key aggregation the minimum stake for a validator would be much higher. 
 More on validator keys . 
 A note on wallets 
 An account is not a wallet. A wallet is an interface or application that lets you interact with your Ethereum account, either an externally-owned account or a contract account. 
 A visual demo 
 Watch Austin walk you through hash functions, and key pairs. 
 Hash function — ETH.BUILD A demonstration of cryptographic hash functions using the ETH.BUILD educational tool. Watch with transcript   
 Key pair — ETH.BUILD A demonstration of public-private key pairs using the ETH.BUILD educational tool. Watch with transcript   
 Further reading 
 
 Understanding Ethereum Accounts   (opens in a new tab) - etherscan 
 
 Know of a community resource that helped you? Edit this page and add it! 
 Related topics 
 
 Smart contracts 
 Transactions 
 
 
 Test your Ethereum knowledge Page last update: November 10, 2026 t   (opens in a new tab) c   (opens in a new tab) S   (opens in a new tab) + 16 See contributors Was this article helpful? Yes No
