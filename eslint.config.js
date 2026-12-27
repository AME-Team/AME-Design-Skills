// ESLint flat config — AME-Design-Skills
//
// strictTypeChecked + stylisticTypeChecked + React Hooks/Refresh + Prettier.
// Every diagnostic (including warnings) fails `npm run lint` / pre-commit:
// the hook runs `eslint --max-warnings=0`.
import js from "@eslint/js";
import globals from "globals";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import tseslint from "typescript-eslint";
import prettier from "eslint-config-prettier";

export default tseslint.config(
  {
    ignores: [".venv", "build", "coverage", "dist", "node_modules"],
  },
  {
    files: ["**/*.{js,mjs,cjs}"],
    extends: [js.configs.recommended],
    languageOptions: {
      ecmaVersion: 2024,
      globals: globals.node,
    },
  },
  {
    files: ["**/*.{ts,tsx}"],
    extends: [
      js.configs.recommended,
      ...tseslint.configs.strictTypeChecked,
      ...tseslint.configs.stylisticTypeChecked,
      reactHooks.configs.flat["recommended-latest"],
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      ecmaVersion: 2024,
      globals: globals.browser,
      parserOptions: {
        project: ["./tsconfig.app.json", "./tsconfig.node.json"],
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      // React event handlers are conventionally written as arrow shorthands
      // (`onClick={() => setFoo(bar)}`); the rule's own option keeps that idiom.
      "@typescript-eslint/no-confusing-void-expression": ["error", { ignoreArrowShorthand: true }],
      ...prettier.rules,
    },
  },
  {
    // Node-side scripts (vite.config.ts, scripts/*.ts) run on Node, not in the browser.
    files: ["vite.config.ts", "scripts/**/*.ts"],
    languageOptions: {
      globals: globals.node,
    },
  },
  {
    // Context files export hooks alongside components; React Refresh only applies
    // to component modules, so the "only export components" rule is not meaningful.
    files: ["src/context/**/*.tsx"],
    rules: {
      "react-refresh/only-export-components": "off",
    },
  },
);
