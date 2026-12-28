// Lists every document of SENAMHI's repository from its own Atom feed. The site
// checks for bots, so a person runs this in the browser console, on a page of
// https://repositorio.senamhi.gob.pe, and saves the result as data/senamhi.json.
(async () => {
  const PAGE_SIZE = 100;
  // The site refuses nothing at this pace.
  const PARALLEL_REQUESTS = 2;
  // Left out: bulletins, outreach and data sets.
  const COMMUNITIES = {
    article: "3df7f87f-3958-4e27-b8ba-dfd4620b9620",
    book: "c82f1eb4-d058-405f-8f2f-adbc400972c6",
    conference: "7bb389d3-7e73-463b-9544-c399dffdae14",
    report: "63360aa8-cdb3-44b6-a4d8-2b00f48d7492",
    thesis: "305a563e-11d8-451f-ab88-ead6250fac59",
    project: "8de5f35c-c49d-4c2d-9cb0-e4f3f0f4f4d7",
    historical: "f35226bb-b14b-4431-901d-e62c84d8951f",
  };

  async function readPage(scope, start) {
    const feed = "/backend/opensearch/search?format=atom&query=*";
    const reply = await fetch(`${feed}&scope=${scope}&rpp=${PAGE_SIZE}&start=${start}`);
    if (!reply.ok) throw new Error(`${reply.status} at ${scope} ${start}`);

    return new DOMParser().parseFromString(await reply.text(), "text/xml");
  }

  function readEntry(entry, community) {
    const text = (name) => entry.querySelector(name)?.textContent ?? "";
    return {
      community,
      handle: text("id"),
      title: text("title"),
      authors: [...entry.querySelectorAll("author > name")].map((name) => name.textContent),
      published: text("published"),
      summary: text("summary"),
    };
  }

  async function listCommunity(community, scope) {
    const documents = [];
    let total = 1;
    while (documents.length < total) {
      const page = await readPage(scope, documents.length);
      total = Number(page.getElementsByTagNameNS("*", "totalResults")[0].textContent);

      const entries = [...page.querySelectorAll("entry")];
      if (entries.length === 0) throw new Error(`${community} ends at ${documents.length}`);
      documents.push(...entries.map((entry) => readEntry(entry, community)));
    }
    return documents;
  }

  const waiting = Object.entries(COMMUNITIES);
  const listed = [];
  async function work() {
    while (waiting.length) listed.push(...(await listCommunity(...waiting.shift())));
  }
  await Promise.all(Array.from({ length: PARALLEL_REQUESTS }, work));

  return JSON.stringify(listed);
})();
