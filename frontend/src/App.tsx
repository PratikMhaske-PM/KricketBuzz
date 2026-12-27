import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Navbar } from "./components/layout/Navbar";
import { Footer } from "./components/layout/Footer";
import { OfflineBanner } from "./components/layout/OfflineBanner";
import { Home } from "./pages/Home";
import { LiveMatches } from "./pages/LiveMatches";
import { MatchCentre } from "./pages/MatchCentre";
import { Login } from "./pages/Login";
import { Signup } from "./pages/Signup";
import { Profile } from "./pages/Profile";
import { AdminDashboard } from "./pages/AdminDashboard";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 2,
      refetchOnWindowFocus: false,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="relative flex min-h-screen flex-col bg-[#FAFAFA] text-[#0A0A0A] overflow-x-hidden">
          <div className="pointer-events-none fixed inset-0 arch-grid z-0" />
          <OfflineBanner />
          <Navbar />
          <main className="relative z-10 flex-1">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/matches" element={<LiveMatches />} />
              <Route path="/matches/:id" element={<MatchCentre />} />
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<Signup />} />
              <Route path="/profile" element={<Profile />} />
              <Route path="/admin" element={<AdminDashboard />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
          <Footer />
        </div>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
