export default function StatusView({ title, message, tone = 'neutral', action }) {
  return (
    <section className={`status-card status-${tone}`}>
      <p className="eyebrow">Myntra Moments</p>
      <h1>{title}</h1>
      <p>{message}</p>
      {action}
    </section>
  );
}
