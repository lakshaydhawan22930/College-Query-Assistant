// Standard inner page: campus-photo banner (optional back link + title), then the page content below.
// `compact` = a shorter banner of fixed height; `wide` = more room left and right (both used by the chat page).
import { Link } from "react-router-dom";

export default function PageLayout({ title, subtitle, back, compact = false, wide = false, children }) {
  const sizes = `${compact ? "compact" : ""} ${wide ? "wide" : ""}`;
  return (
    <>
      <header className={`page-banner ${sizes}`}>
        <div className="page-banner-inner">
          {back && <Link to={back.to} className="banner-back">← {back.label}</Link>}
          <h1>{title}</h1>
          {subtitle && <p>{subtitle}</p>}
        </div>
      </header>
      <div className={`page-body ${sizes}`}>{children}</div>
    </>
  );
}
