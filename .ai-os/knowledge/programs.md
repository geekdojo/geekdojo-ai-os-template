# Program and product tree

A **program** groups products that serve a shared goal. A **product** is something a customer can use. A product can span several application repositories. Each repository has a specific responsibility.

For example, a delivery operations program could include a dispatch dashboard and a driver app. The dashboard could have separate web and API repositories. A story about a saved filter needs to identify which of those repositories will change.

## Register a product

1. Copy the [program brief](../templates/program.md) to `programs/<program-slug>.md` in this folder, or use the program already listed below.
2. Copy the [product brief](../templates/product.md) to `products/<product-slug>.md`. Fill in its issue tracker and application repository map separately. Record any missing application details as open questions.
3. Link both pages in the tree below using relative paths such as `programs/delivery.md` and `products/dispatch.md`. Link the product from the program with `../products/dispatch.md` and the program from the product with `../programs/delivery.md`. Name the decision owner with their GitHub login, so every session knows whose word counts. A single product can start with one program and one row.
4. Link the product brief to at least one numbered [decision](index.md#decisions). If the product has a GitHub Project, [add its row to boards.json](../boards.md#save-the-connection) and [give it the eight states](../boards.md#give-it-the-eight-states). Then run `python3 .ai-os/verify.py --brain` in the checkout you changed.

## Tree

| Program and link | Product and link | Customer outcome | Decision owner |
| --- | --- | --- | --- |
| {{FILL}} | {{FILL}} | {{FILL}} | {{FILL}} |

The product brief owns the repository map. Use the tracker for the changing list of epics, features and stories.
