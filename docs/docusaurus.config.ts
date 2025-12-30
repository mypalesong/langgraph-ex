import {themes as prismThemes} from 'prism-react-renderer';
import type {Config} from '@docusaurus/types';
import type * as Preset from '@docusaurus/preset-classic';

const config: Config = {
  title: 'LangGraph 예제 가이드',
  tagline: '기초부터 중급까지 단계별 LangGraph 학습',
  favicon: 'img/favicon.ico',

  future: {
    v4: true,
  },

  // GitHub Pages 배포 설정
  url: 'https://mypalesong.github.io',
  baseUrl: '/langgraph-ex/',

  organizationName: 'mypalesong',
  projectName: 'langgraph-ex',
  deploymentBranch: 'guide-pages',
  trailingSlash: false,

  onBrokenLinks: 'warn',

  i18n: {
    defaultLocale: 'ko',
    locales: ['ko'],
  },

  presets: [
    [
      'classic',
      {
        docs: {
          sidebarPath: './sidebars.ts',
          editUrl: 'https://github.com/mypalesong/langgraph-ex/tree/main/docs/',
          routeBasePath: '/',
        },
        blog: false,
        theme: {
          customCss: './src/css/custom.css',
        },
      } satisfies Preset.Options,
    ],
  ],

  themeConfig: {
    image: 'img/langgraph-social-card.png',
    colorMode: {
      defaultMode: 'dark',
      respectPrefersColorScheme: true,
    },
    navbar: {
      title: 'LangGraph 가이드',
      logo: {
        alt: 'LangGraph Logo',
        src: 'img/logo.svg',
      },
      items: [
        {
          type: 'docSidebar',
          sidebarId: 'tutorialSidebar',
          position: 'left',
          label: '예제',
        },
        {
          href: 'https://github.com/mypalesong/langgraph-ex',
          label: 'GitHub',
          position: 'right',
        },
      ],
    },
    footer: {
      style: 'dark',
      links: [
        {
          title: '문서',
          items: [
            {
              label: '시작하기',
              to: '/',
            },
            {
              label: '기초 예제',
              to: '/category/beginner',
            },
            {
              label: '중급 예제',
              to: '/category/intermediate',
            },
          ],
        },
        {
          title: '참고 자료',
          items: [
            {
              label: 'LangGraph 공식 문서',
              href: 'https://langchain-ai.github.io/langgraph/',
            },
            {
              label: 'LangChain 문서',
              href: 'https://python.langchain.com/',
            },
          ],
        },
        {
          title: '소스 코드',
          items: [
            {
              label: 'GitHub',
              href: 'https://github.com/mypalesong/langgraph-ex',
            },
          ],
        },
      ],
      copyright: `Copyright © ${new Date().getFullYear()} LangGraph Examples. Built with Docusaurus.`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
      additionalLanguages: ['python', 'bash'],
    },
  } satisfies Preset.ThemeConfig,
};

export default config;
