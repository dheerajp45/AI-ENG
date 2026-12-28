import { ContinueCard, CourseSummary, ModuleIndex } from "@/components/Home";
import { JsonLd } from "@/components/JsonLd";
import { SITE_DESCRIPTION, SITE_NAME, SITE_URL } from "@/lib/site";

export default function HomePage() {
  return (
    <main id="main" className="page">
      <JsonLd
        data={{ "@context": "https://schema.org", "@type": "WebSite", name: SITE_NAME, url: SITE_URL, description: SITE_DESCRIPTION, inLanguage: "en" }}
      />
      <section className="hero">
        <div>
          <h1>Become a production AI engineer</h1>
          <p className="lead">
            An ordered path from zero to shipping AI features. You learn what the job is, work through the modules one at
            a time, and build real projects along the way.
          </p>
          <ContinueCard />
          <p className="hero-note">
            A personal learning project, made with AI help and may have mistakes. Spot one?{" "}
            <a href="mailto:hi@dheerajp.in">hi@dheerajp.in</a>
          </p>
        </div>
        <div className="how">
          <h2>How this site works</h2>
          <ol>
            <li>
              <strong>Read the first module</strong>
              <p>General information about AI engineering. No coding.</p>
            </li>
            <li>
              <strong>Open one module at a time</strong>
              <p>You only see that module’s lessons, not the whole course.</p>
            </li>
            <li>
              <strong>Finish the lessons, then build the project</strong>
              <p>Tick what you can do. When a project unlocks, stop reading and ship it.</p>
            </li>
          </ol>
        </div>
      </section>

      <section aria-labelledby="modules-title">
        <div className="index-head">
          <h2 id="modules-title">Modules</h2>
          <CourseSummary />
        </div>
        <ModuleIndex />
      </section>

      <section id="disclaimer" className="disclaimer" aria-labelledby="disclaimer-title">
        <h2 id="disclaimer-title">Disclaimer</h2>
        <ul className="bullets">
          <li>This is a personal learning project, not professional or career advice.</li>
          <li>
            It is not affiliated with any course, author, publisher, or company linked or mentioned.
          </li>
          <li>
            Code examples that call paid APIs use your own keys — you are responsible for your keys and bills.
          </li>
          <li>
            Made with the help of AI tools and checked by me, but it can still have mistakes. Always verify with
            the linked sources.
          </li>
          <li>External links go to sites I do not control.</li>
          <li>
            Corrections or suggestions? Email <a href="mailto:hi@dheerajp.in">hi@dheerajp.in</a> or{" "}
            <a href="https://github.com/dheerajp45/AI-ENG/issues" target="_blank" rel="noopener noreferrer">
              open a GitHub issue on the repo
            </a>
            .
          </li>
        </ul>
      </section>
    </main>
  );
}
