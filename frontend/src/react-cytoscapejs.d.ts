declare module "react-cytoscapejs" {
  import type { CSSProperties } from "react";
  interface CytoscapeComponentProps {
    elements: unknown[];
    style?: CSSProperties;
    stylesheet?: unknown;
    layout?: unknown;
    cy?: (cy: unknown) => void;
    [key: string]: unknown;
  }
  const CytoscapeComponent: (props: CytoscapeComponentProps) => JSX.Element;
  export default CytoscapeComponent;
}
