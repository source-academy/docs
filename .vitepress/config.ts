import { defineConfig } from "vitepress";

export default defineConfig({
  title: "Source Academy Documentation",
  description: "Documentation for Source Academy",

  lang: "en-US",
  // Published at the root of https://docs.sourceacademy.org: the landing page, and the folders developer, educator and
  // learner (see .github/workflows/deploy.yml). The other root folders (/backend, /javascript, /ocaml, /python, /scheme, /torch and the older ones) belong
  // to other publishers, so this site keeps its own files under docs-assets.
  base: "/",
  assetsDir: "docs-assets",
  cleanUrls: true,
  srcDir: "app",
  outDir: "dist",

  head: [
    [
      "link",
      {
        rel: "icon",
        type: "image/x-icon",
        href: "/docs-assets/img/sourcepower.ico",
      },
    ],
  ],

  themeConfig: {
    logo: "/docs-assets/img/sourcepower.ico",
    siteTitle: "Source Academy Documentation",

    nav: [
      {
        text: "Languages",
        items: [
          { text: "JavaScript", link: "/javascript/", target: "_self" },
          { text: "Python", link: "/python/", target: "_self" },
          { text: "Scheme", link: "/scheme/", target: "_self" },
          { text: "OCaml", link: "/ocaml/", target: "_self" },
          {
            text: "All languages and tools",
            link: "/developer/languages-and-tools",
          },
        ],
      },
      {
        text: "Libraries",
        items: [
          {
            text: "Modules",
            link: "https://source-academy.github.io/modules/documentation/",
          },
          { text: "torch", link: "/torch/", target: "_self" },
        ],
      },
      { text: "Developer", link: "/developer/" },
      { text: "Educator", link: "/educator/" },
      { text: "Learner", link: "/learner/" },
      { text: "About", link: "https://about.sourceacademy.org/" },
      {
        text: "GitHub",
        link: "https://github.com/source-academy",
      },
    ],

    sidebar: {
      "/developer/": [
        {
          text: "Developers",
          items: [
            { text: "Contributing", link: "/developer/contributing" },
            {
              text: "Writing documentation",
              link: "/developer/writing-documentation",
            },
            {
              text: "Languages and tools",
              link: "/developer/languages-and-tools",
            },
            { text: "The backend API", link: "/developer/backend-api" },
            {
              text: "Keeping the organisation healthy",
              link: "/developer/keeping-the-organisation-healthy",
            },
            {
              text: "Writing a visualizer plugin",
              link: "/developer/writing-a-visualizer-plugin",
            },
            {
              text: "Declaring editor commands",
              link: "/developer/declaring-editor-commands",
            },
            { text: "Node.js version", link: "/developer/node-version" },
            {
              text: "Cleaning up comments",
              link: "/developer/comment-cleanup",
            },
          ],
        },
        {
          text: "Writing a language",
          items: [
            { text: "Overview", link: "/developer/slangs/" },
            { text: "The evaluator", link: "/developer/slangs/evaluator" },
            {
              text: "Editor support",
              link: "/developer/slangs/editor-support",
            },
            {
              text: "Language documentation",
              link: "/developer/slangs/documentation",
            },
            {
              text: "Testing and releasing",
              link: "/developer/slangs/publishing",
            },
          ],
        },
        {
          text: "Architecture",
          items: [
            { text: "Design documents", link: "/developer/design-documents" },
            { text: "Overview", link: "/developer/architecture/" },
            { text: "Frontend", link: "/developer/architecture/frontend" },
            { text: "Backend", link: "/developer/architecture/backend" },
            { text: "Grader", link: "/developer/architecture/grader" },
            {
              text: "Directories",
              link: "/developer/architecture/directories",
            },
            {
              text: "Course languages",
              link: "/developer/architecture/course-languages",
            },
            { text: "Conductor", link: "/developer/architecture/conductor" },
            { text: "Evaluators", link: "/developer/architecture/evaluators" },
            {
              text: "Plugins and modules",
              link: "/developer/architecture/plugins-and-modules",
            },
            {
              text: "Editor commands",
              link: "/developer/architecture/editor-commands",
            },
            { text: "Textbooks", link: "/developer/architecture/textbooks" },
            { text: "Deployment", link: "/developer/architecture/deployment" },
            {
              text: "A run and a submission",
              link: "/developer/architecture/run-and-submission",
            },
          ],
        },
      ],
      "/educator/": [
        {
          text: "Educators",
          items: [
            { text: "Languages of your course", link: "/educator/languages" },
            { text: "Assessment configuration", link: "/educator/assessment/" },
            { text: "Achievements", link: "/educator/achievements" },
          ],
        },
      ],
      "/learner/": [
        {
          text: "Learners",
          items: [
            { text: "The REPL", link: "/learner/repl" },
            { text: "Keyboard shortcuts", link: "/learner/keyboard-shortcuts" },
            { text: "Versions and names", link: "/learner/versions-and-names" },
          ],
        },
      ],
    },

    footer: {
      message: "Built with VitePress.",
      copyright: `Copyright © ${new Date().getFullYear()} Source Academy.`,
    },

    socialLinks: [
      { icon: "github", link: "https://github.com/source-academy" },
    ],

    search: {
      provider: "local",
    },
  },
});
