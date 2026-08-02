const searchModes = [
  ['Text Search', 'Find images from a natural-language prompt.'],
  ['Image Search', 'Use a reference image to retrieve visually similar results.'],
  ['Hybrid Search', 'Blend image and text signals for more precise retrieval.'],
];

const stack = ['FastAPI', 'React', 'SigLIP', 'FAISS', 'Python'];
const features = [
  'Fast semantic search',
  'Hybrid retrieval',
  'Dataset indexing',
  'Cosine similarity search',
  'Responsive UI',
];

export function About() {
  return (
    <main className="aboutPage">
      <section className="aboutHero">
        <h1 className="aboutTitle">Semantic image retrieval for custom datasets.</h1>
        <p>
          CBIR Image Search helps users turn an image folder into a searchable visual dataset
          using modern multimodal embeddings and vector similarity search.
        </p>
      </section>

      <section className="aboutGrid">
        <article className="aboutCard largeAboutCard">
          <h2>Project Overview</h2>
          <p>
            Content-Based Image Retrieval searches by the meaning and visual content of images,
            not just filenames or tags. The system embeds images and queries into the same semantic
            space so users can search with text, an example image, or a weighted combination of both.
          </p>
        </article>

        <article className="aboutCard">
          <h2>Dataset Workflow</h2>
          <p>
            Users prepare an image dataset, build embeddings, create the vector index, then search
            the indexed collection from the main search experience.
          </p>
        </article>
      </section>

      <section className="modeShowcase">
        {searchModes.map(([title, description]) => (
          <article key={title} className="aboutCard modeCard">
            <h3>{title}</h3>
            <p>{description}</p>
          </article>
        ))}
      </section>

      <section className="aboutGrid twoColumns">
        <article className="aboutCard technologyCard">
          <h2>Technology Stack</h2>
          <div className="pillGroup technologyPills">
            {stack.map((item) => <span key={item}>{item}</span>)}
          </div>
        </article>

        <article className="aboutCard">
          <h2>Features</h2>
          <div className="featureList">
            {features.map((item) => <span key={item}>{item}</span>)}
          </div>
        </article>
      </section>

      <section className="developerSection">
        <div className="developerAvatar">RN</div>
        <div className="developerContent">
          <span className="sectionKicker">About Author</span>
          <h2>Built by Raafat Nagy</h2>
          <p className="developerRole">AI Engineer · Computer Vision · Retrieval Systems</p>
          <p>
            AI Engineer specializing in Computer Vision, NLP, Retrieval-Augmented Generation (RAG), and AI-powered applications. Passionate about building scalable machine learning systems with clean architecture and intuitive user experiences.
          </p>
          <div className="developerLinks">
            <a href="https://github.com/Raafat-Nagy" target="_blank" rel="noreferrer">GitHub <span aria-hidden="true">↗</span></a>
            <a href="https://www.linkedin.com/in/raafat-nagy" target="_blank" rel="noreferrer">LinkedIn <span aria-hidden="true">↗</span></a>
          </div>
        </div>
      </section>
    </main>
  );
}
