import { isMocked } from "../api.js";

export function Loading({ children = "Loading…" }) {
  return (
    <p className="status" role="status">
      {children}
    </p>
  );
}

export function Message({ title, children }) {
  return (
    <div className="message" role="status">
      {title && <p className="message-title">{title}</p>}
      {children && <p>{children}</p>}
    </div>
  );
}

export function ErrorMessage({ error }) {
  if (!error) return null;
  return (
    <div className="message error" role="alert">
      <p className="message-title">Something went wrong</p>
      <p>{error.message}</p>
    </div>
  );
}

export function MockNotice({ endpoint }) {
  if (!isMocked(endpoint)) return null;
  return (
    <p className="mock-notice">
      Showing sample data: the <code>/api/{endpoint}</code> endpoint isn't connected yet.
    </p>
  );
}
