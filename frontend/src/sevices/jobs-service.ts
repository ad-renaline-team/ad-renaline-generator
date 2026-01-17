import type { CreateJobReq, CreateJobRes, GetJobStatusReq, GetJobStatusRes } from "@/contracts/jobs-contract";
import { API_CONFIG } from "@/config/api-config";
import api from "@/lib/api";

export const jobsService = {
    async createJob(data: CreateJobReq): Promise<CreateJobRes> {
        return await api.post<CreateJobRes>(API_CONFIG.createJob(), data)
    },

    async retryJob(data: CreateJobReq): Promise<CreateJobRes> {
        return await api.post<CreateJobRes>(API_CONFIG.createJob() + "?retry=true", data)
    },

    async getJobStatus(job_id: GetJobStatusReq): Promise<GetJobStatusRes> {
        return await api.get<GetJobStatusRes>(API_CONFIG.getJobStatus(job_id))
    }
}