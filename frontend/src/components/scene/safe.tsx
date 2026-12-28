import { Component, type ReactNode } from "react";

// A graphics card that gives up must not take the page with it.
export class Safe extends Component<{ instead: ReactNode; onFail: () => void; children: ReactNode }, { broken: boolean }> {
  override state = { broken: false };
  static getDerivedStateFromError() { return { broken: true }; }
  override componentDidCatch() { this.props.onFail(); }
  override render() { return this.state.broken ? this.props.instead : this.props.children; }
}
