# Program and product tree

A **program** groups products that serve a shared goal. A **product** is something a customer can use. A product can span several application repositories. Each repository has a specific responsibility.

## Register a product

Keep one brief per file directly in `programs/` or `products/`. Each folder starts with a blank `_template.md`. Copy it for each brief and leave the original intact. Link every real brief in the tree below. Only visible links count. Keep unregistered drafts outside those two folders.

1. Copy the [program brief](programs/_template.md) to `programs/<program-slug>.md`, or use the program already listed below.
2. Copy the [product brief](products/_template.md) to `products/<product-slug>.md`. Set its default issue repository in **Issue tracker**. Start each **Source** field with the application's GitHub URL. Add an **Issue repository** field for each extra repository used only for issues. Record missing details as open questions.
3. Link both pages in the tree below using their paths from the repository root. In the program’s **Products** field link each member on the same line using `../products/<slug>.md`. Link back from the product’s **Program and owner** field with `../programs/<slug>.md`. These two links establish membership for shared decisions. Keep references to other teams in the body of the brief. Name the decision owner with their GitHub login, so every session knows whose word counts. A single product can start with one program and one row.
4. Follow the program brief to find shared [decisions](index.md#decisions). Add a product decision only when the owner makes a lasting choice. A new program or product can have none. Leave the list empty or write “No decisions yet.” Never borrow another product’s choice to complete setup.
5. If the product has a GitHub Project, [add its row to boards.json](process/boards.md#save-the-connection) and [give it the eight states](process/boards.md#give-it-the-eight-states). Then run `python3 scripts/verify.py --brain` in the checkout you changed.

## Tree

| Program and link | Product and link | Customer outcome | Decision owner |
| --- | --- | --- | --- |
| {{FILL}} | {{FILL}} | {{FILL}} | {{FILL}} |

The product brief owns the repository map. One [GitHub Project](process/boards.md) tracks a product's epics, features and stories across those repositories. A story may live in one repository and change another.
