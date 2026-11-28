import { Header } from "./Header";
import { Providers } from "./providers";
import { Routes } from "./routes";

export function App() {
  return (
    <Providers>
      <div className="flex h-dvh flex-col">
        <Header />
        <div className="flex min-h-0 flex-1 flex-col overflow-x-hidden overflow-y-auto">
          <Routes />
        </div>
      </div>
    </Providers>
  );
}
