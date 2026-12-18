import { Link } from "react-router";

import { PageHead } from "../components/ui";

export const NotFoundPage = () => (
  <div className="page narrow">
    <PageHead title="Page not found" lead={<>That page doesn't exist. <Link to="/">Back to today</Link>.</>} />
  </div>
);
