export function ErrorAlert({ message }) {
  if (!message) return null;
  return <div className="errorAlert">{message}</div>;
}
