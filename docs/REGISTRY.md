# MCP Registry release

This repository contains the manifest for io.github.ahmedsaeed1-eng/polish-studio-mcp version 0.1.1.

The distribution is available at [PyPI](https://pypi.org/project/polish-studio-mcp/0.1.1/). The registry registration is a separate manual operation; this document does not assert a successful registry listing.

The maintainer-only [registry workflow](../.github/workflows/registry.yml) checks out the immutable release commit `0ef656fabc47ff63b560ca4123d1481a9a7abb8f`, checks the public package and its ownership marker, verifies the official publisher archive checksum, and uses GitHub OIDC. It never runs automatically on pushes or pull requests. A maintainer can run it from the default branch in GitHub Actions only when publishing this exact version is intended.

For later versions, publish the matching distribution first, update the manifest and checksum-pinned release workflow, then verify the resulting public registry entry.

See [official MCP Registry guidance](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/quickstart.mdx).
