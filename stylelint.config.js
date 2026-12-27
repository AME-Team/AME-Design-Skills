// Stylelint config — AME-Design-Skills
//
// stylelint-config-standard plus the minimum Tailwind CSS v4 adjustments.
/** @type {import("stylelint").Config} */
export default {
  extends: ["stylelint-config-standard"],
  ignoreFiles: ["**/node_modules/**", "**/.venv/**", "**/dist/**", "**/build/**"],
  rules: {
    // Tailwind CSS v4 resolves the bare `@import "tailwindcss"` specifier itself;
    // rewriting it to url(...) breaks the Tailwind Vite plugin.
    "import-notation": null,
    // Tailwind v4 directives are not part of the CSS specification.
    "at-rule-no-unknown": [
      true,
      {
        ignoreAtRules: [
          "theme",
          "source",
          "utility",
          "variant",
          "custom-variant",
          "apply",
          "reference",
          "plugin",
        ],
      },
    ],
    // Tailwind v4 stores design tokens in @theme with custom property names.
    "custom-property-pattern": null,
  },
};
