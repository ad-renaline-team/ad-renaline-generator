import type { VariantProps } from "class-variance-authority";
import * as React from "react";
import { Button, type buttonVariants } from "../ui/button";

export const GenerateButton = ({
  variant = "default",
  asChild = false,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof buttonVariants> & {
    asChild?: boolean;
  }) => {
  return (
    <Button
      asChild={asChild}
      variant={variant}
      size="default"
      className="w-full sm:w-auto px-4 py-3 sm:px-6 sm:py-4 lg:px-8 lg:py-6 text-sm sm:text-base lg:text-lg font-semibold gap-2 sm:gap-3 transition-all hover:scale-105"
      {...props}
    />
  );
};
