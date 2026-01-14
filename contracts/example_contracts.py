import smartpy as sp
from smartpy.templates import fa2_lib as fa2

# Main template for FA2 contracts
main = fa2.main

@sp.module
def my_module():
    import main
    record_type: type = sp.record(price=sp.mutez, seller=sp.address, metadata=sp.bytes, editions=sp.nat).layout(("price", ("seller", ("metadata", "editions"))))


    class NFTContract(
        main.Admin,
        main.Fungible,
        main.OnchainviewBalanceOf,
    ):
        def __init__(self, admin_address, contract_metadata, ledger, token_metadata):
            main.OnchainviewBalanceOf.__init__(self)
            main.Fungible.__init__(self, contract_metadata, ledger, token_metadata)
            main.Admin.__init__(self, admin_address)
            self.data.merkle_root = sp.bytes("0x00")
            self.data.huge_image_index = 0
            self.data.sales = sp.cast(sp.big_map({}), sp.big_map[sp.bytes, sp.record(price=sp.mutez, seller=sp.address, editions_left=sp.nat, token_id=sp.nat)])

        @sp.entrypoint
        def purchase_nft(self, payload: bytes, signature: sp.signature):
            # Unpack the data to extract price, seller, metadata, and editions
            data = sp.unpack(payload, sp.record(
                price=sp.mutez,
                seller=sp.key,
                metadata=sp.bytes,
                editions=sp.nat
            ).layout(("price", ("seller", ("metadata", "editions"))))).unwrap_some(error="INVALID_PAYLOAD")

            assert data.price == sp.amount, "PRICE_MISMATCH"
            seller_address =  sp.to_address(sp.implicit_account(sp.hash_key(data.seller)))
            if data.price > sp.mutez(0):
                sp.send(seller_address, data.price)
            assert sp.check_signature(data.seller, signature, payload), "INVALID_SIGNATURE"
            token_id = self.data.next_token_id
            match self.data.sales.get_opt(sp.blake2b(payload)):
                case None:
                    self.data.sales[sp.blake2b(payload)] = sp.record(price=data.price, seller=seller_address, editions_left=sp.as_nat(data.editions-1), token_id=token_id)
                    self.data.next_token_id += 1
                case Some(sale):
                    assert sale.editions_left > 0, "SOLD_OUT"
                    self.data.sales[sp.blake2b(payload)] = sp.record(price=data.price, seller=seller_address, editions_left=sp.as_nat(sale.editions_left - 1), token_id=sale.token_id)
                    token_id = sale.token_id
            if not self.data.token_metadata.contains(token_id):
                self.data.token_metadata[token_id] = sp.record(
                    token_id=token_id,
                    token_info={
                        "": data.metadata
                    }
                )
            ledger_key = (sp.sender, token_id)
            current_balance = self.data.ledger.get(ledger_key, default=0)
            self.data.ledger[ledger_key] = current_balance + 1

def compile_all(dir):
    @sp.add_test()
    def compile_nft():
        scenario = sp.test_scenario(f"{dir}/my_nft")
        admin = sp.test_account("Admin")
        nft = my_module.NFTContract(
            admin.address, sp.big_map(), {}, []
        )
        scenario += nft