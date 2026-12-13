// Lesson 5, challenge 3: the argument parser that clap writes for you.
use std::path::PathBuf;

#[derive(Debug, PartialEq)]
struct Args {
    /// JSON file written by embed.py
    file: PathBuf,
    /// id of the record to use as the query
    like: u32,
    /// how many results to print
    k: usize,
}

/// Read `--file <path> --like <id> [-k <number>]`, in any order.
fn parse_args(args: &[String]) -> Result<Args, String> {
    todo!("walk the arguments two at a time, fill in file, like and k, then check the required ones")
}
