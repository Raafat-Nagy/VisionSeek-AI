import { useEffect, useState } from 'react';
import { getStats, searchHybrid, searchImage, searchText } from '../api/search';
import { ErrorAlert } from '../components/ErrorAlert';
import { ImageModal } from '../components/ImageModal';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { SearchForm } from '../components/SearchForm';
import { SearchResults } from '../components/SearchResults';
import { StatisticsPanel } from '../components/StatisticsPanel';

const thresholdByMode = {
  text: '0.08',
  image: '0.50',
  hybrid: '0.30',
};

const createInitialValues = (mode = 'text') => ({
  query: '',
  image: null,
  topK: 5,
  threshold: thresholdByMode[mode],
  imageWeight: 0.7,
});

export function Home() {
  const [mode, setMode] = useState('text');
  const [values, setValues] = useState(createInitialValues('text'));
  const [results, setResults] = useState(null);
  const [stats, setStats] = useState(null);
  const [backendStats, setBackendStats] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [previewResult, setPreviewResult] = useState(null);

  const refreshStats = () => {
    getStats().then(setBackendStats).catch(() => setBackendStats(null));
  };

  useEffect(() => {
    refreshStats();
  }, []);

  const updateValue = (key, value) => {
    setValues((current) => ({ ...current, [key]: value }));
  };

  const changeMode = (nextMode) => {
    setMode(nextMode);
    setError('');
    setValues((current) => ({ ...current, threshold: thresholdByMode[nextMode] }));
  };

  const clear = () => {
    setValues(createInitialValues(mode));
    setResults(null);
    setStats(null);
    setError('');
  };

  const validate = () => {
    if ((mode === 'text' || mode === 'hybrid') && !values.query.trim()) {
      return 'Enter a query to search.';
    }
    if ((mode === 'image' || mode === 'hybrid') && !values.image) {
      return 'Upload an image to search.';
    }
    if (Number(values.topK) <= 0) return 'Top-K must be greater than 0.';
    if (values.threshold === '') return 'Threshold is required.';
    if (Number(values.threshold) < -1 || Number(values.threshold) > 1) {
      return 'Threshold must be between -1 and 1.';
    }
    return '';
  };

  const submit = async (event) => {
    event.preventDefault();
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }

    setLoading(true);
    setError('');
    try {
      let response;
      if (mode === 'text') {
        response = await searchText({ query: values.query, topK: values.topK, threshold: values.threshold });
      } else if (mode === 'image') {
        response = await searchImage({ image: values.image, topK: values.topK, threshold: values.threshold });
      } else {
        response = await searchHybrid({
          image: values.image,
          text: values.query,
          imageWeight: values.imageWeight,
          topK: values.topK,
          threshold: values.threshold,
        });
      }
      setResults(response.results);
      setStats(response.stats);
      refreshStats();
    } catch (err) {
      setError(err.message || 'Search failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="searchPage">
      <section className="heroMinimal">
        <h1>AI Image Retrieval</h1>
        <p>Search datasets with natural language, reference images, or both.</p>
      </section>

      <SearchForm
        mode={mode}
        values={values}
        onModeChange={changeMode}
        onChange={updateValue}
        onSubmit={submit}
        onClear={clear}
        loading={loading}
      />

      <div className="feedbackRow">
        <ErrorAlert message={error} />
        {loading && <LoadingSpinner />}
      </div>

      <div className="resultsLayout">
        <SearchResults results={results} onPreview={setPreviewResult} />
        <StatisticsPanel stats={stats} backendStats={backendStats} />
      </div>

      <ImageModal result={previewResult} onClose={() => setPreviewResult(null)} />
    </main>
  );
}
