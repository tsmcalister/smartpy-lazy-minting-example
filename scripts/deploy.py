import os
from pathlib import Path
import base64

from dotenv import load_dotenv
load_dotenv()

from pytezos import pytezos, ContractInterface
from pytezos.crypto.key import Key
from pytezos.michelson.parse import michelson_to_micheline
from pytezos.michelson.types import MichelsonType

def load_contract(name):
    contract_path = os.path.join("build", name, "step_001_cont_0_contract.tz")
    return ContractInterface.from_file(contract_path)


def get_first_originated_contract(opg):
    return opg.opg_result['contents'][0]['metadata']['operation_result']['originated_contracts'][0]


def pack_payload(price: int, seller_address: str, metadata: bytes, editions: int):
    """Pack payload in the same format as the contract expects."""
    ty = MichelsonType.match(
        michelson_to_micheline(
            "pair (mutez %price) (pair (key %seller) (pair (bytes %metadata) (nat %editions)))"
        )
    )
    return ty.from_python_object((price, seller_address, metadata, editions)).pack()

if __name__ == "__main__":
    # Connect to ghostnet
    pt = pytezos.using(key=os.environ["TZ_SECRET_KEY"], shell="https://ghostnet.smartpy.io")
    print(f"Main account: {pt.key.public_key_hash()}")

    # Deploy contract
    nft = load_contract("my_nft")
    storage = {
        "administrator": pt.key.public_key_hash(),
        "metadata": {},
        "operators": {},
        "token_metadata": {},
        "supply": {},
        "ledger": {},
        "next_token_id": 0,
        "huge_image_index": 0,
        "merkle_root": bytes.fromhex("00"),
        "sales": {},
    }
    opg = pt.origination(script=nft.script(initial_storage=storage)).send(min_confirmations=1)
    nft_contract = get_first_originated_contract(opg)
    print(f"NFT deployed at: {nft_contract}")

    nft = pt.contract(nft_contract)

    # Generate two seller keys
    seller1 = Key.generate(export=False)
    seller2 = Key.generate(export=False)
    print(f"Seller 1 public key: {seller1.public_key()}")
    print(f"Seller 2 public key: {seller2.public_key()}")

    # Create metadata for seller 1's NFT
    metadata1 = "ipfs://example1".encode()
    price1 = 100_000  # 0.1 tez in mutez
    editions1 = 3

    # Create metadata for seller 2's NFT
    metadata2 = "ipfs://example2".encode()
    price2 = 200_000  # 0.2 tez in mutez
    editions2 = 2

    # Pack and sign payloads
    payload1 = pack_payload(price1, seller1.public_key(), metadata1, editions1)
    signature1 = seller1.sign(payload1)
    print(f"Seller 1 signature: {signature1}")

    payload2 = pack_payload(price2, seller2.public_key(), metadata2, editions2)
    signature2 = seller2.sign(payload2)
    print(f"Seller 2 signature: {signature2}")

    # Main account purchases editions from seller 1 (mint 2 editions)
    print("\n--- Purchasing from Seller 1 ---")
    for i in range(2):
        opg = nft.purchase_nft(
            payload=payload1,
            signature=signature1,
        ).with_amount(price1).send(min_confirmations=1)
        print(f"Purchased edition {i+1} from seller 1, tx: {opg.hash()}")

    # Main account purchases editions from seller 2 (mint 2 editions)
    print("\n--- Purchasing from Seller 2 ---")
    for i in range(2):
        opg = nft.purchase_nft(
            payload=payload2,
            signature=signature2,
        ).with_amount(price2).send(min_confirmations=1)
        print(f"Purchased edition {i+1} from seller 2, tx: {opg.hash()}")

    print("\n--- Done! ---")
    print(f"Contract address: {nft_contract}")
