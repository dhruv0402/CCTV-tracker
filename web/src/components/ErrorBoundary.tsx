import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message || "Unexpected rendering error." };
  }

  componentDidCatch(_error: Error, _info: ErrorInfo) {
    // Error details stay in client state; avoid leaking sensitive data to external consoles.
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="mx-auto mt-12 max-w-lg rounded-xl border border-rose-500/40 bg-slate-900 p-6 text-slate-100">
          <h2 className="text-lg font-semibold text-rose-300">Something went wrong</h2>
          <p className="mt-2 text-sm text-slate-300">{this.state.message}</p>
          <button
            onClick={() => this.setState({ hasError: false, message: "" })}
            className="mt-4 rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium hover:bg-sky-500"
          >
            Retry
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
