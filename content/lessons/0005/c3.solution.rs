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
    let mut file: Option<PathBuf> = None;
    let mut like: Option<u32> = None;
    let mut k: usize = 5;

    let mut i = 0;
    while i < args.len() {
        let flag = args[i].as_str();
        if flag != "--file" && flag != "--like" && flag != "-k" {
            return Err(format!("unexpected argument '{}'", flag));
        }
        let value = args.get(i + 1).ok_or(format!("{} needs a value", flag))?;
        let invalid = format!("invalid value '{}' for {}", value, flag);
        match flag {
            "--file" => file = Some(PathBuf::from(value)),
            "--like" => like = Some(value.parse::<u32>().map_err(|_| invalid)?),
            _ => k = value.parse::<usize>().map_err(|_| invalid)?,
        }
        i += 2;
    }

    Ok(Args {
        file: file.ok_or(String::from("--file is required"))?,
        like: like.ok_or(String::from("--like is required"))?,
        k,
    })
}
