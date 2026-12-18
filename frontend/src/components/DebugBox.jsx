export default function DebugBox({ status, errors, title }) {
  if (status === "success" || !Array.isArray(errors) || errors.length === 0) {
    return null;
  }

  return (
    <details className="debug-box">
      <summary>{title}</summary>
      <ul>
        {errors.map((err, idx) => (
          <li key={idx}>{err}</li>
        ))}
      </ul>
    </details>
  );
}
