import { createRouter } from "@solidjs/router";
import { Errored, lazy, type Component } from "solid-js";

import { listFindings, readEvidence, readOverview, readQuestion, readStudy } from "./api.ts";
import { Failure } from "./layout/failure.tsx";
import { Frame } from "./layout/frame.tsx";
import { apiSearch, parseQuery } from "./search/query.ts";
import { track } from "./unfinished.ts";

/** A page whose code is read when a link to it is pointed at, or when it opens. */
const page = (load: () => Promise<Component>) =>
  lazy(() => track(load().then((component) => ({ default: component }))));

// Each route reads its data when a link to it is pointed at or pressed, so the page has its
// words when it opens. worker/pages.ts names the same files and data for a first visit.
const Router = createRouter({
  routes: [
    {
      path: "/",
      component: page(() => import("./pages/home.tsx").then((file) => file.HomePage)),
      preload: () => void Promise.allSettled([readOverview(), readEvidence()]),
    },
    {
      path: "/hallazgos",
      component: page(() => import("./pages/findings.tsx").then((file) => file.FindingsPage)),
      preload: ({ location }) => void listFindings(apiSearch(parseQuery(location.query))),
    },
    {
      path: "/preguntas",
      component: page(() => import("./pages/questions.tsx").then((file) => file.QuestionsPage)),
      preload: () => void readOverview(),
    },
    {
      path: "/preguntas/:slug",
      component: page(() => import("./pages/question.tsx").then((file) => file.QuestionPage)),
      preload: ({ params }) => void readQuestion(params.slug ?? ""),
    },
    {
      path: "/estudios/:id",
      component: page(() => import("./pages/study.tsx").then((file) => file.StudyPage)),
      preload: ({ params }) => void readStudy(params.id ?? ""),
    },
    {
      path: "/vacios",
      component: page(() => import("./pages/gaps.tsx").then((file) => file.GapsPage)),
      preload: () => void readEvidence(),
    },
    {
      path: "/datos",
      component: page(() => import("./pages/data.tsx").then((file) => file.DataPage)),
      preload: () => void readOverview(),
    },
    {
      path: "/metodo",
      component: page(() => import("./pages/method.tsx").then((file) => file.MethodPage)),
      preload: () => void readOverview(),
    },
    {
      path: "*rest",
      component: page(() => import("./pages/missing.tsx").then((file) => file.MissingPage)),
    },
  ],
});

export function App() {
  return (
    <Errored fallback={(_, retry) => <Failure onRetry={retry} />}>
      <Router>{(props) => <Frame>{props.children}</Frame>}</Router>
    </Errored>
  );
}
