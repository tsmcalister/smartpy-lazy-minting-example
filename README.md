# Lazy Minting Example

This repo shows an example using the tzmerkle library to lazily store an NFT on-chain by issuing editions for each chunk submitted. In a sense the storage is delayed and fractionalised among the people who pay to store the NFT on-chain. 

Does this make sense? probably not. But it combines a few different things that are useful building blocks.

since we are continuously appending to a bigmap entry the gas cost is rising with each call. We could also store each chunk in a new bigmap entry and that way scale infinitely (but then it's scattered among multiple entries).

## Requirements

This repo uses `uv` and `python3.13` furthermore `pytezos` might require system libraries to be installed.

If everything is installed a simple

```
uv sync
```

should do the trick.
Then either install the package in editable mode:

```
uv pip install -e .
```

or add this directory to your `PYTHONPATH`.

Then you need to add a deployer secret key to your environment variables or .env file.

e.g.:
```
TZ_SECRET_KEY=edsk3a1oJvYMi4YwdFJGgmE9bN5yqEy7HL3e4TryyeAS62xTfgMcUj
```

> NOTE: Don't use the secret key of your main wallet. Instead create a new one and fund it from your main wallet. Then (if applicable) switch admin rights over to your main wallet programatically after deployment.

## Compliation

Smartpy stores `test scenario` output in folders named after the scenarios.
To compile we can set up test scenarios that simply instantiate the contract.

See `contracts/example_contracts.py`, specifically the `compile_all` function.

```
python scripts/compile.py
```

## Deployment

Deployment is handled via `pytezos`:

1. Load the compiled *.contract.tz files
2. Dynamically construct the initial storage
3. Originate the contracts
4. Call entrypoints to wire the contracts together

Run:
```
python scripts/deploy.py
```