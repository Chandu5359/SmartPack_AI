export default function Offline() {
  return (
    <div className="offline">
      <h1>The SmartPack engine isn’t running</h1>
      <p>Start it from the project folder, then refresh this page:</p>
      <pre>uvicorn api.main:app --port 8000</pre>
    </div>
  );
}
