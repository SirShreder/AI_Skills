# Name Collision

- If the name exists under either root, **MUST** ask the user to choose one of:
  - **(a) Refine** the existing skill.
  - **(b) Choose another name.** The new name is treated as manually typed.
  - **(c) Replace** the existing skill. The decision is recorded now; the existing skill **MUST NOT** be modified or deleted before Phase 4 Step 6 passes.
- If both roots contain a skill with the chosen name, **MUST** ask which one the choice applies to, and record that root in the requirements block.
- The skill in the unselected root is left untouched.
- **MUST NOT** merge.
