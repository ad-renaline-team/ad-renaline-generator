import { compose } from "@/lib/utils";

import { withTheme } from "./with-theme";

export const withProviders = compose(
    withTheme,
);