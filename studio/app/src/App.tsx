import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import GeneratePage from "./pages/GeneratePage";
import VoicesPage from "./pages/VoicesPage";
import DatasetPage from "./pages/DatasetPage";
import SettingsPage from "./pages/SettingsPage";

function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<GeneratePage />} />
        <Route path="/voices" element={<VoicesPage />} />
        <Route path="/record" element={<DatasetPage />} />
        <Route path="/dataset" element={<DatasetPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Routes>
    </Layout>
  );
}

export default App;
