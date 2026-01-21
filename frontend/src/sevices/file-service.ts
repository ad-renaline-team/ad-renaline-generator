import { API_CONFIG } from "@/config/api-config";
import api from "@/lib/api";

export const fileService = {
    async getFile(fileId: string): Promise<Blob> {
        const response = await api.get<Blob>(API_CONFIG.getFile(fileId), null, {
            responseType: "blob",
        });
        return response;
    }
}