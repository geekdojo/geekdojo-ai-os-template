# Program and product tree

A **program** groups products that serve a shared goal. A **product** is something a customer can use. A product can span several application repositories. Each repository has a specific responsibility.

For example, a delivery operations program could include a dispatch dashboard and a driver app. The dashboard could have separate web and API repositories. A story about a saved filter needs to identify which of those repositories will change.

## Register a product

1. Copy the [program brief](../templates/program.md) to `programs/<program-slug>.md` in this folder, or use the program already listed below.
2. Copy the [product brief](../templates/product.md) to `products/<product-slug>.md`. Fill in its issue tracker and application repository map separately. Record any missing application details as open questions.
3. Link both pages in the tree below using relative paths such as `programs/delivery.md` and `products/dispatch.md`. Link the product from the program with `../products/dispatch.md` and the program from the product with `../programs/delivery.md`. A single product can start with one program and one row.

## Tree

| Program and link | Product and link | Customer outcome | Decision owner |
| --- | --- | --- | --- |
| {{FILL}} | {{FILL}} | {{FILL}} | {{FILL}} |

The product brief owns the repository map. Use the tracker for the changing list of epics, features and stories.
