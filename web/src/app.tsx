import { createRouter, type RoutePreloadFunc } from "@solidjs/router";
import { Errored, lazy, type Component } from "solid-js";

import { listFindings, readEvidence, readOverview, readQuestion, readStudy } from "./api.ts";
import { Failure } from "./layout/failure.tsx";
import { Frame } from "./layout/frame.tsx";
import { apiSearch, parseQuery } from "./search/query.ts";
import { track } from "./unfinished.ts";

/** A page whose code is read when a link to it is pointed at, or when it opens. */
const page = <Name extends string>(load: () => Promise<Record<Name, Component>>, component: Name) =>
  lazy(() => track(load()), { export: component });

/**
 * Reads the data of a page when a link to it is pointed at or pressed, so it has its words when
 * it opens. The first page of a visit comes with its data.
 */
const ahead =
  (read: (...[route]: Parameters<RoutePreloadFunc>) => Promise<unknown>): RoutePreloadFunc =>
  (route) => {
    if (route.intent !== "initial") read(route).catch(() => {});
  };

const Router = createRouter({
  routes: [
    {
      path: "/",
      component: page(() => import("./pages/home.tsx"), "HomePage"),
      preload: ahead(readOverview),
    },
    {
      path: "/hallazgos",
      component: page(() => import("./pages/findings.tsx"), "FindingsPage"),
      preload: ahead(({ location }) => listFindings(apiSearch(parseQuery(location.query)))),
    },
    {
      path: "/preguntas",
      component: page(() => import("./pages/questions.tsx"), "QuestionsPage"),
      preload: ahead(readOverview),
    },
    {
      path: "/preguntas/:slug",
      component: page(() => import("./pages/question.tsx"), "QuestionPage"),
      preload: ahead(({ params }) => readQuestion(params.slug ?? "")),
    },
    {
      path: "/estudios/:id",
      component: page(() => import("./pages/study.tsx"), "StudyPage"),
      preload: ahead(({ params }) => readStudy(params.id ?? "")),
    },
    {
      path: "/vacios",
      component: page(() => import("./pages/gaps.tsx"), "GapsPage"),
      preload: ahead(readEvidence),
    },
    {
      path: "/datos",
      component: page(() => import("./pages/data.tsx"), "DataPage"),
      preload: ahead(readOverview),
    },
    {
      path: "/metodo",
      component: page(() => import("./pages/method.tsx"), "MethodPage"),
      preload: ahead(readOverview),
    },
    {
      path: "*rest",
      component: page(() => import("./pages/missing.tsx"), "MissingPage"),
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
