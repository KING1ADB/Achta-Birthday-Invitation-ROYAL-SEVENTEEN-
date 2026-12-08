import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router";
import { AdminPage } from "./pages/AdminPage";
import { HomePage } from "./pages/HomePage";
import { InvitationPage } from "./pages/InvitationPage";
import { WishlistPage } from "./pages/WishlistPage";

export const App: React.FC = () => (
  <BrowserRouter>
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/invite/:token" element={<InvitationPage />} />
      <Route path="/invite/:token/wishlist" element={<WishlistPage />} />
      <Route path="/admin" element={<AdminPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </BrowserRouter>
);

export default App;
