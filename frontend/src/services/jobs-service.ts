import type { CreateJobReq, CreateJobRes, GetJobStatusReq, GetJobStatusRes } from "@/contracts/jobs-contract";
import { API_CONFIG } from "@/config/api-config";
import api from "@/lib/api";

type CreateJobOptions = {
    retry?: boolean;
    storiesMode?: boolean;
};

const buildCreateUrl = ({ retry, storiesMode }: CreateJobOptions = {}) => {
    const params = new URLSearchParams();
    if (retry) params.set("retry", "true");
    if (storiesMode) params.set("stories_mode", "true");
    const query = params.toString();
    return query ? `${API_CONFIG.createJob()}?${query}` : API_CONFIG.createJob();
};

export const jobsService = {
    async createJob(data: CreateJobReq, options?: CreateJobOptions): Promise<CreateJobRes> {
        return await api.post<CreateJobRes>(buildCreateUrl(options), data)
    },

    async retryJob(data: CreateJobReq, options?: CreateJobOptions): Promise<CreateJobRes> {
        return await api.post<CreateJobRes>(buildCreateUrl({ ...options, retry: true }), data)
    },

    async getJobStatus(job_id: GetJobStatusReq): Promise<GetJobStatusRes> {
        return await api.get<GetJobStatusRes>(API_CONFIG.getJobStatus(job_id))
    }
}
