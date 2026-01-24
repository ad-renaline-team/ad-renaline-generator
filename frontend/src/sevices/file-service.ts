import { API_CONFIG } from "@/config/api-config";
import api from "@/lib/api";

export const fileService = {
    async getFile(job_id: string, imgIdx: number): Promise<Blob> {
        const response = await api.get<Blob>(API_CONFIG.getFile(job_id) + `?image_index=${imgIdx}`, null, {
            responseType: "blob",
        });
        return response;
    }
}