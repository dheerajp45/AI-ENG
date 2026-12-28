import { ContinueCard, CourseSummary, ModuleIndex } from "@/components/Home";

export default function HomePage() {
  return (
    <main id="main" className="page">
      <section className="hero">
        <div>
          <h1>Become a production AI engineer</h1>
          <p className="lead">
            An ordered path from zero to shipping AI features. You learn what the job is, work through the modules one at
            a time, and build real projects along the way.
          </p>
          <ContinueCard />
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
    </main>
  );
}
