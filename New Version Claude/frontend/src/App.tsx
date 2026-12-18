import { useEffect } from "react";
import { BrowserRouter } from "react-router-dom";
import { useAuth } from "./store/auth";
import AppRoutes from "./routes";

export default function App() {
  const { accessToken, loadMe, user } = useAuth();
  useEffect(() => { if (accessToken && !user) loadMe(); }, [accessToken, user, loadMe]);
  return <BrowserRouter><AppRoutes /></BrowserRouter>;
}