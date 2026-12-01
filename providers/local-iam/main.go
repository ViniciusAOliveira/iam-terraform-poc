package main

import (
	"context"
	"log"

	"example.invalid/terraform-provider-localiam/internal/provider"
	"github.com/hashicorp/terraform-plugin-framework/providerserver"
)

func main() {
	err := providerserver.Serve(context.Background(), provider.New, providerserver.ServeOpts{
		Address: "registry.terraform.io/local/localiam",
	})
	if err != nil {
		log.Fatal(err)
	}
}
