
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import ProtectedLayout from "./components/ProtectedLayout";
import ScrollToTop from "./components/ScrollToTop";

import Login from "./features/auth/Login";
import Register from "./features/auth/Register";

import Landing from "./pages/LandingPage.jsx";
import Dashboard from "./pages/Dashboard";
import GuestPrediction from "./pages/GuestPrediction";
import GuestPredictionReport from "./pages/GuestPredictionReport";

import StudentProfile from "./features/profile/StudentProfile";
import PredictionHistory from "./features/predictions/PredictionHistory";
import PredictionReport from "./features/predictions/PredictionReport";
import PredictionAnalysis from "./features/predictions/PredictionAnalysis";

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ScrollToTop />

        <Routes>
          {/* Public authentication routes */}
          <Route
            path="/login"
            element={<Login />}
          />

          <Route
            path="/register"
            element={<Register />}
          />

          {/* Public guest prediction routes */}
          <Route
            path="/guest-prediction"
            element={<GuestPrediction />}
          />

          <Route
            path="/guest-prediction/report"
            element={<GuestPredictionReport />}
          />

          {/* Protected routes with shared navigation */}
          <Route element={<ProtectedRoute />}>
            <Route element={<ProtectedLayout />}>
              <Route
                path="/dashboard"
                element={<Dashboard />}
              />

              <Route
                path="/profile"
                element={<StudentProfile />}
              />

              {/* New authenticated prediction analysis route */}
              <Route
                path="/prediction-analysis"
                element={<PredictionAnalysis />}
              />

              {/* Prediction history */}
              <Route
                path="/prediction-history"
                element={<PredictionHistory />}
              />

              {/* Existing saved report route */}
              <Route
                path="/prediction-history/:predictionId"
                element={<PredictionReport />}
              />
            </Route>
          </Route>

          {/* Landing page */}
          <Route
            path="/"
            element={<Landing />}
          />

          {/* Unknown routes */}
          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
